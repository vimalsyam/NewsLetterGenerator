import html
import logging
import re

logger = logging.getLogger(__name__)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
DESCRIPTION_MAX_CHARS = 300


def clean_and_filter(items: list[dict]) -> list[dict]:
    """Strip HTML, normalize whitespace, truncate descriptions, filter non-English."""
    cleaned = []
    for item in items:
        item = item.copy()
        item["text"] = _clean_text(item.get("text", ""))
        item["title"] = _clean_text(item.get("title", ""))
        if not _is_english(item["text"] + " " + item["title"]):
            logger.debug("Filtered non-English item: %s", item.get("url", ""))
            continue
        cleaned.append(item)
    logger.info("Cleaned %d items (%d filtered)", len(cleaned), len(items) - len(cleaned))
    return cleaned


def _clean_text(text: str) -> str:
    text = html.unescape(text)
    text = _HTML_TAG_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    if len(text) > DESCRIPTION_MAX_CHARS:
        text = text[:DESCRIPTION_MAX_CHARS].rsplit(" ", 1)[0] + "..."
    return text


def _is_english(text: str) -> bool:
    if not text or len(text.strip()) < 20:
        return True  # too short to detect reliably, keep it
    try:
        from langdetect import detect, LangDetectException
        return detect(text) == "en"
    except Exception:
        return True  # on any detection error, keep the item
