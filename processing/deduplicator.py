import logging
from urllib.parse import urlparse, urlencode, parse_qs, urlunparse

logger = logging.getLogger(__name__)

# UTM and tracking params to strip from URLs before comparison
_TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "ref", "referrer", "s", "t", "si",
}


def deduplicate(items: list[dict]) -> list[dict]:
    """Remove duplicate items based on normalized URL. First occurrence wins."""
    seen: set[str] = set()
    unique: list[dict] = []
    for item in items:
        key = _normalize_url(item.get("url", ""))
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(item)
    removed = len(items) - len(unique)
    if removed:
        logger.info("Deduplicated %d items (removed %d duplicates)", len(unique), removed)
    return unique


def _normalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip().rstrip("/").lower())
    filtered_qs = {
        k: v for k, v in parse_qs(parsed.query).items()
        if k not in _TRACKING_PARAMS
    }
    clean_query = urlencode(filtered_qs, doseq=True)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", clean_query, ""))
