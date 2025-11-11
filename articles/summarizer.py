import os
from services.summarization_service import summarize_article, SummarizationError


def summarize_text(text: str) -> str:
    """
    Return a short summary for the given text ->
    If OPENAI_API_KEY exists, the code will try a real call.
    Otherwise it returns a local stub so development is unblocked.
    """
    text = (text or "").strip()
    if not text:
        return "No content to summarize."

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        # Local stub - fake call just for the program wont crash
        trimmed = text.replace("\n", " ")
        return f"Summary: {trimmed[:200]}..."

    # Optional - real OpenAI call - install 'openai' in requirements if real request is needed
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        prompt = f"Summarize the following article in 3 to 4 short sentences:\n\n{ text[:6000] }"
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        # If anything fails, fall back to stub so the endpoint still works
        trimmed = text.replace("\n", " ")
        return f"Summary: {trimmed[:200]}..."
