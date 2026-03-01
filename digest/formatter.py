import logging
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from jinja2 import Environment, FileSystemLoader

import config

logger = logging.getLogger(__name__)

_TEMPLATES_DIR = Path(__file__).parent / "templates"

_FORMAT_TEMPLATE = {
    "top3": "top3.html",
    "by_source": "by_source.html",
    "by_topic": "by_topic.html",
}


def render_digest(
    ranked_items: list[dict],
    learning_context: dict,
    digest_id: str,
    partial_note: str = "",
) -> tuple[str, str]:
    """Render the digest HTML and generate a subject line.
    Returns (html_content, subject_line)."""
    digest_format = learning_context.get("digest_format", "top3")
    template_file = _FORMAT_TEMPLATE.get(digest_format, "top3.html")

    env = Environment(loader=FileSystemLoader(str(_TEMPLATES_DIR)), autoescape=True)
    template = env.get_template(template_file)

    items_with_links = [_inject_feedback_urls(item, digest_id) for item in ranked_items]
    update_context_url = f"{config.FEEDBACK_BASE_URL}/update"

    today = date.today().strftime("%B %d, %Y")
    subject_line = _build_subject(ranked_items, learning_context)

    if digest_format == "top3":
        must_reads = [i for i in items_with_links if i.get("is_must_read")]
        rest_items = [i for i in items_with_links if not i.get("is_must_read")]
        html = template.render(
            date=today,
            subject_line=subject_line,
            must_reads=must_reads,
            rest_items=rest_items,
            digest_id=digest_id,
            update_context_url=update_context_url,
            partial_note=partial_note,
        )
    elif digest_format == "by_source":
        grouped = _group_by(items_with_links, "source")
        html = template.render(
            date=today,
            subject_line=subject_line,
            grouped_items=grouped,
            digest_id=digest_id,
            update_context_url=update_context_url,
            partial_note=partial_note,
        )
    elif digest_format == "by_topic":
        grouped = _group_by_topic(items_with_links)
        html = template.render(
            date=today,
            subject_line=subject_line,
            grouped_items=grouped,
            digest_id=digest_id,
            update_context_url=update_context_url,
            partial_note=partial_note,
        )
    else:
        raise ValueError(f"Unknown digest_format: {digest_format!r}")

    return html, subject_line


def _inject_feedback_urls(item: dict, digest_id: str) -> dict:
    item = item.copy()
    base = config.FEEDBACK_BASE_URL + "/api/feedback"
    common = {"item_id": item["item_id"], "digest_id": digest_id, "title": item.get("title", "")[:100]}
    item["useful_url"] = base + "?" + urlencode({**common, "value": "useful"})
    item["not_useful_url"] = base + "?" + urlencode({**common, "value": "not_useful"})
    return item


def _build_subject(items: list[dict], context: dict) -> str:
    must_reads = [i for i in items if i.get("is_must_read")]
    total = len(items)
    if must_reads:
        top_title = must_reads[0].get("title", "")[:40]
        return f"3 Must-Reads: {top_title}… + {total - 3} More"
    return f"Your Daily Learning Digest — {total} items curated for you"


def _group_by(items: list[dict], key: str) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        grouped[item.get(key, "other")].append(item)
    return dict(grouped)


def _group_by_topic(items: list[dict]) -> dict[str, list[dict]]:
    """Simple keyword-based topic grouping. GPT already provided justifications;
    we infer topic from source + title keywords."""
    TOPIC_KEYWORDS = {
        "Agent Tools & MCP": ["mcp", "agent", "tool", "function call", "tool use"],
        "Production Patterns": ["production", "deploy", "scale", "cost", "monitoring", "observability"],
        "LLM Theory & Research": ["paper", "research", "arxiv", "study", "theory", "benchmark"],
        "RAG & Retrieval": ["rag", "retrieval", "embedding", "vector", "search", "index"],
        "Quick Wins & Tactics": [],  # catch-all
    }
    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        text = (item.get("title", "") + " " + item.get("text", "")).lower()
        assigned = False
        for topic, keywords in TOPIC_KEYWORDS.items():
            if keywords and any(kw in text for kw in keywords):
                grouped[topic].append(item)
                assigned = True
                break
        if not assigned:
            grouped["Quick Wins & Tactics"].append(item)
    return {k: v for k, v in grouped.items() if v}
