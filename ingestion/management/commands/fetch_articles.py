import os
import logging
from datetime import datetime
from urllib.parse import urlparse

import requests
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, IntegrityError

from articles.models import Article

# Helpers
def parse_iso8601(dt: str):
    """
    Parse ISO 8601 timestamps like '2025-11-04T09:00:00Z' into aware datetimes.
    Falls back gracefully if format is unexpected.
    """
    if not dt:
        return None
    try:
        # Chang the 'Z' ending to +00:00
        if dt.endswith("Z"):
            dt = dt.replace("Z", "+00:00")
        return datetime.fromisoformat(dt)
    except Exception:
        return None


class ExternalAPIError(Exception):
    """High-level error for external API failures."""


def fetch_json(api_url: str, params: dict, headers: dict, timeout: int = 10) -> dict:
    """
    Call the external API with sane defaults and robust error handling.
    Returns parsed JSON (dict) or raises ExternalAPIError.
    """
    try:
        resp = requests.get(api_url, params=params, headers=headers, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as e:
        logging.error("Failed HTTP to %s (params=%s): %s", api_url, params, e)
        raise ExternalAPIError("Error contacting News API")

    try:
        return resp.json()
    except ValueError:
        logging.error("Invalid JSON from %s (status=%s, body head=%r)", api_url, resp.status_code, resp.text[:300])
        raise ExternalAPIError("Invalid data format from API")

# Command
class Command(BaseCommand):
    help = "Fetch news articles from a public API and store them in the DB."

    def add_arguments(self, parser):
        parser.add_argument(
            "--query",
            type=str,
            default=os.getenv("NEWS_DEFAULT_QUERY", "technology"),
            help="Keyword to search for, default from NEWS_DEFAULT_QUERY",
        )
        parser.add_argument(
            "--language",
            type=str,
            default=os.getenv("NEWS_DEFAULT_LANGUAGE", "en"),
            help="Language code, default from NEWS_DEFAULT_LANGUAGE",
        )
        parser.add_argument(
            "--max",
            type=int,
            default=20,
            help="Max number of articles to save",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Do not write to DB, only print what would happen",
        )

    def handle(self, *args, **options):
        # Basic logging (safe no-op if project already configures logging)
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

        api_url = os.getenv("NEWS_API_URL")
        api_key = os.getenv("NEWS_API_KEY")

        if not api_url:
            raise CommandError("NEWS_API_URL is not set.")
        if not api_key:
            self.stdout.write(self.style.WARNING("NEWS_API_KEY is not set - requests will likely fail."))

        query = options["query"]
        language = options["language"]
        max_save = options["max"]
        dry_run = options["dry_run"]

        self.stdout.write(
            self.style.NOTICE(
                f"Fetching articles: query='{query}', language='{language}', max={max_save}, dry_run={dry_run}"
            )
        )

        # Inspect field lengths from the model (avoids magic numbers)
        url_max = Article._meta.get_field("url").max_length or 200
        title_max = Article._meta.get_field("title").max_length or 255
        source_max = Article._meta.get_field("source").max_length or 100

        saved = 0
        seen_urls = set()

        # Example params for NewsAPI "everything" endpoint
        params = {
            "q": query,
            "language": language,
            "pageSize": min(max_save, 100),  # NewsAPI limit per page
            "sortBy": "publishedAt",
        }
        headers = {"X-Api-Key": api_key} if api_key else {}

        # ---- External call (safe) ----
        try:
            data = fetch_json(api_url, params=params, headers=headers, timeout=10)
        except ExternalAPIError as e:
            raise CommandError(str(e))

        # NewsAPI style payload - adapt if you use another provider
        # Expected fields inside each article: title, description/content, url, publishedAt, source
        articles = data.get("articles") or data.get("data") or []
        self.stdout.write(self.style.NOTICE(f"Received {len(articles)} items."))

        for raw in articles:
            if saved >= max_save:
                break

            title = (raw.get("title") or "").strip()
            content = (raw.get("content") or raw.get("description") or "").strip()
            url = (raw.get("url") or "").strip()
            published = parse_iso8601(raw.get("publishedAt"))

            # Extract source name
            source_name = ""
            src = raw.get("source")
            if isinstance(src, dict):
                source_name = (src.get("name") or "").strip()

            # Skip invalid/empty URL (url is unique key on our model)
            if not url:
                continue

            # Skip overly long URLs that won't fit the DB constraint
            if len(url) > url_max:
                self.stdout.write(self.style.WARNING(f"skip too-long url ({len(url)}>{url_max}): {url[:120]}..."))
                continue

            # De-dup within this batch
            if url in seen_urls:
                continue
            seen_urls.add(url)

            # Clean/fallback for source name
            if not source_name:
                try:
                    source_name = urlparse(url).netloc
                except Exception:
                    source_name = "unknown"

            # Truncate fields to fit DB constraints
            safe_title = title[:title_max] if title else ""
            safe_source = source_name[:source_max] if source_name else ""

            if dry_run:
                self.stdout.write(f"[DRY RUN] Would save: {safe_title[:80]!r} - {url}")
                saved += 1
                continue

            # Write to DB with deduplication on url
            try:
                with transaction.atomic():
                    obj, created = Article.objects.update_or_create(
                        url=url,
                        defaults={
                            "title": safe_title,
                            "content": content or "",
                            "published_date": published,
                            "source": safe_source,
                        },
                    )
                    saved += 1
                    action = "created" if created else "updated"
                    # Use WARNING to make it visible in docker logs - tweak as you like
                    self.stdout.write(self.style.WARNING(f"{action}: id={obj.id} url={url}"))
            except IntegrityError as e:
                # Race conditions or unexpected duplicates
                self.stdout.write(self.style.WARNING(f"skip duplicate: {url} ({e})"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"failed to save {url}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Done. Saved or updated {saved} article(s)."))
