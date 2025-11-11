# ingestion/tasks.py
import os
from celery import shared_task
from django.core.management import call_command


@shared_task
def fetch_articles_task(query=None, language=None, max_items=20, dry_run=False):
    """
    Wraps the Django management command 'fetch_articles' so Celery can run it
    either manually (delay/apply_async) or automatically via Celery Beat.
    """

    # Build the command arguments dynamically
    args = []

    # Add query, language, etc., falling back to environment defaults if missing
    args += ["--query", query or os.getenv("NEWS_DEFAULT_QUERY", "technology")]
    args += ["--language", language or os.getenv("NEWS_DEFAULT_LANGUAGE", "en")]
    args += ["--max", str(max_items)]
    if dry_run:
        args.append("--dry-run")

    # Run the Django management command directly inside the container
    call_command("fetch_articles", *args)
