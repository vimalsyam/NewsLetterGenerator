import hashlib
import logging

import config

logger = logging.getLogger(__name__)


def rank_and_flag(scored_items: list[dict], top_n: int = config.TOP_N, must_read_count: int = config.MUST_READ_COUNT) -> list[dict]:
    """Sort by score descending, take top N, flag top must_read_count as Must-Reads.
    Also assigns a stable item_id to each item."""
    sorted_items = sorted(scored_items, key=lambda x: x.get("score", 0), reverse=True)
    top_items = sorted_items[:top_n]
    for i, item in enumerate(top_items):
        item["is_must_read"] = i < must_read_count
        item["item_id"] = _make_item_id(item.get("url", "") or item.get("id", str(i)))
    logger.info("Ranked %d items; top score=%.0f", len(top_items), top_items[0].get("score", 0) if top_items else 0)
    return top_items


def _make_item_id(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:12]
