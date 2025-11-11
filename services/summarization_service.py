from django.core.cache import cache
from django.conf import settings
from articles.models import Article

from .summarizer_strategy import TextSummarizer

class SummarizationError(Exception):
    pass


CACHE_KEY_TPL = "article-summary:{article_id}:v2"  # Version bumped because the flow changed


def summarize_article(article_id: int) -> str:
    # 1) Retrieve the article
    try:
        article = Article.objects.get(pk=article_id)
    except Article.DoesNotExist:
        raise SummarizationError("Article not found")

    # 2) Check cache
    cache_key = CACHE_KEY_TPL.format(article_id=article.id)
    cached = cache.get(cache_key)
    if cached:
        return cached

    # 3) Choose the summarization strategy (currently only text-based)
    strategy = TextSummarizer()

    text = article.content or article.title or ""
    if not text.strip():
        raise SummarizationError("No content to summarize")

    summary = strategy.summarize(text)

    # 4) Store result in cache
    ttl = getattr(settings, "SUMMARY_CACHE_TTL", 86400)
    cache.set(cache_key, summary, timeout=ttl)
    return summary
