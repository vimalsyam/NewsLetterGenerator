import logging
from datetime import datetime, timedelta, timezone

from apify_client import ApifyClient

import config
from storage import supabase_client

logger = logging.getLogger(__name__)

ACTOR_ID = "apidojo/tweet-scraper"


def fetch_tweets(list_url: str = config.TWITTER_LIST_URL, max_items: int = config.TWITTER_MAX_ITEMS) -> list[dict]:
    """Fetch tweets from a Twitter list via Apify.
    Falls back to cached data on any failure."""
    try:
        client = ApifyClient(config.APIFY_API_TOKEN)
        run_input = {
            "listUrls": [list_url],
            "maxItems": max_items,
            "queryType": "Latest",
        }
        logger.info("Starting Apify Twitter actor run...")
        run = client.actor(ACTOR_ID).call(run_input=run_input)
        items = []
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        for tweet in client.dataset(run["defaultDatasetId"]).iterate_items():
            created_at = _parse_date(tweet.get("createdAt", ""))
            if created_at and created_at < cutoff:
                continue
            items.append(_normalize_tweet(tweet))

        logger.info("Fetched %d tweets from Apify", len(items))
        supabase_client.cache_raw_items("twitter", items)
        return items
    except Exception as exc:
        logger.warning("Twitter ingestion failed (%s), falling back to cache", exc)
        cached = supabase_client.get_cached_items("twitter")
        logger.info("Using %d cached tweets", len(cached))
        return cached


def _normalize_tweet(tweet: dict) -> dict:
    url = tweet.get("url") or tweet.get("twitterUrl") or ""
    return {
        "id": tweet.get("id", ""),
        "title": f"Tweet by @{tweet.get('author', {}).get('userName', 'unknown')}",
        "text": tweet.get("text", ""),
        "url": url,
        "source": "twitter",
        "author": tweet.get("author", {}).get("userName", ""),
        "published_at": tweet.get("createdAt", ""),
        "engagement": {
            "likes": tweet.get("likeCount", 0),
            "retweets": tweet.get("retweetCount", 0),
            "replies": tweet.get("replyCount", 0),
        },
    }


def _parse_date(date_str: str) -> datetime | None:
    if not date_str:
        return None
    for fmt in ("%a %b %d %H:%M:%S +0000 %Y", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None
