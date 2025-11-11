from abc import ABC, abstractmethod

# ABC
class BaseSummarizerStrategy(ABC):
    @abstractmethod
    def summarize(self, content: str) -> str:
        ...


# Core shared path
def _normalize_text(text: str) -> str:
    """
    Normalize text by trimming and replacing newlines.
    """
    text = (text or "").strip().replace("\r", " ").replace("\n", " ")
    return text


def _summarize_core(text: str) -> str:
    """
    The single CORE entry point:
    - Normalize the text
    - Call the actual summarizer (OpenAI or stub in articles.summarizer)
    """
    from articles.summarizer import summarize_text  # Local import to avoid circular dependencies
    cleaned = _normalize_text(text)
    return summarize_text(cleaned)


# --- Strategies ---
class TextSummarizer(BaseSummarizerStrategy):
    """Handles plain text or article content summarization."""
    def summarize(self, content: str) -> str:
        return _summarize_core(content)
