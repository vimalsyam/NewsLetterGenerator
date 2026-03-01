import logging
from datetime import datetime, timedelta, timezone

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config
from storage import supabase_client

logger = logging.getLogger(__name__)


def fetch_videos(
    channel_ids: list[str] = config.YOUTUBE_CHANNEL_IDS,
    max_results: int = config.YOUTUBE_MAX_RESULTS,
) -> list[dict]:
    """Fetch recent YouTube videos (last 24h) from the given channel IDs.
    Falls back to cached data on any failure."""
    try:
        youtube = build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
        items = []
        for channel_id in channel_ids:
            channel_items = _fetch_channel_videos(youtube, channel_id, max_results, cutoff)
            items.extend(channel_items)

        logger.info("Fetched %d YouTube videos", len(items))
        supabase_client.cache_raw_items("youtube", items)
        return items
    except HttpError as exc:
        logger.warning("YouTube API error (%s), falling back to cache", exc)
        cached = supabase_client.get_cached_items("youtube")
        logger.info("Using %d cached YouTube videos", len(cached))
        return cached
    except Exception as exc:
        logger.warning("YouTube ingestion failed (%s), falling back to cache", exc)
        cached = supabase_client.get_cached_items("youtube")
        return cached


def _fetch_channel_videos(youtube, channel_id: str, max_results: int, published_after: str) -> list[dict]:
    response = (
        youtube.search()
        .list(
            part="snippet",
            channelId=channel_id,
            maxResults=max_results,
            order="date",
            publishedAfter=published_after,
            type="video",
        )
        .execute()
    )
    items = []
    for item in response.get("items", []):
        snippet = item["snippet"]
        video_id = item["id"]["videoId"]
        items.append({
            "id": video_id,
            "title": snippet.get("title", ""),
            "text": snippet.get("description", ""),
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "source": "youtube",
            "author": snippet.get("channelTitle", ""),
            "published_at": snippet.get("publishedAt", ""),
            "engagement": {},
        })
    return items
