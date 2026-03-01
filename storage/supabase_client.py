import json
import logging
from datetime import date, datetime, timezone

from supabase import create_client, Client

import config

logger = logging.getLogger(__name__)

_client: Client | None = None


def _get_client() -> Client:
    global _client
    if _client is None:
        _client = create_client(config.SUPABASE_URL, config.SUPABASE_SERVICE_KEY)
    return _client


def get_learning_context() -> dict:
    client = _get_client()
    response = client.table("learning_context").select("*").eq("id", 1).single().execute()
    return response.data


def log_digest_run(
    digest_id: str,
    items_scored: int,
    items_sent: int,
    format_used: str,
    status: str = "success",
    error_message: str | None = None,
) -> None:
    client = _get_client()
    client.table("digest_runs").upsert({
        "digest_id": digest_id,
        "run_date": date.today().isoformat(),
        "items_scored": items_scored,
        "items_sent": items_sent,
        "format_used": format_used,
        "status": status,
        "error_message": error_message,
    }).execute()


def log_feedback_event(
    item_id: str,
    digest_id: str,
    value: str,
    item_title: str = "",
    item_url: str = "",
) -> None:
    client = _get_client()
    client.table("feedback_events").insert({
        "item_id": item_id,
        "digest_id": digest_id,
        "value": value,
        "item_title": item_title,
        "item_url": item_url,
    }).execute()


def get_recent_precision(days: int = 3) -> float | None:
    """Returns useful/(useful+not_useful) ratio over the last `days` days.
    Returns None if there is not enough data (fewer than 5 feedback events)."""
    client = _get_client()
    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    response = (
        client.table("feedback_events")
        .select("value")
        .gte("clicked_at", cutoff)
        .execute()
    )
    events = response.data
    if len(events) < 5:
        return None
    useful = sum(1 for e in events if e["value"] == "useful")
    return useful / len(events)


def cache_raw_items(source: str, items: list[dict]) -> None:
    client = _get_client()
    client.table("raw_items_cache").upsert({
        "source": source,
        "items_json": items,
        "cached_at": datetime.now(timezone.utc).isoformat(),
    }).execute()


def update_learning_context(payload: dict) -> None:
    """Upsert the single learning_context row (id=1) with the given fields."""
    payload = {**payload, "last_updated": datetime.now(timezone.utc).isoformat()}
    _get_client().table("learning_context").update(payload).eq("id", 1).execute()


def get_cached_items(source: str) -> list[dict]:
    client = _get_client()
    try:
        response = (
            client.table("raw_items_cache")
            .select("items_json")
            .eq("source", source)
            .single()
            .execute()
        )
        return response.data["items_json"] or []
    except Exception:
        return []
