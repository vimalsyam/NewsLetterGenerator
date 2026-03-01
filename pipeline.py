"""Main pipeline orchestrator. Called by GitHub Actions daily."""
import logging
import sys
from datetime import date

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def run(force_run: bool = False) -> None:
    """Run the full digest pipeline.

    Args:
        force_run: If True, bypasses the delivery_interval check and raises on
                   failure instead of calling sys.exit(1). Used by the Streamlit
                   "Get Instant Newsletter" button.
    """
    from delivery.resend_client import send_alert
    digest_id = f"digest-{date.today().isoformat()}"
    items_scored = 0
    items_sent = 0
    format_used = "unknown"
    status = "success"
    error_message = None
    partial_notes: list[str] = []

    try:
        # 1. Load learning context
        from storage.supabase_client import get_learning_context, log_digest_run
        logger.info("Loading learning context...")
        learning_context = get_learning_context()
        format_used = learning_context.get("digest_format", "top3")

        # 1a. Interval check — skip if weekly and today is not Monday (bypassed when force_run=True)
        if not force_run:
            if learning_context.get("delivery_interval", "daily") == "weekly" and date.today().weekday() != 0:
                logger.info("delivery_interval=weekly and today is not Monday — skipping digest")
                return

        # 2. Ingest content
        logger.info("Ingesting Twitter content...")
        from ingestion.twitter_apify import fetch_tweets
        twitter_items = fetch_tweets()
        if not twitter_items:
            partial_notes.append("Twitter section may be incomplete due to API limits.")

        logger.info("Ingesting YouTube content...")
        from ingestion.youtube_api import fetch_videos
        youtube_items = fetch_videos()
        if not youtube_items:
            partial_notes.append("YouTube section may be incomplete due to API limits.")

        all_items = twitter_items + youtube_items
        if not all_items:
            logger.error("Zero items ingested from all sources")
            send_alert(
                subject="[Digest] Ingestion failed — no content today",
                body="All content sources returned zero items. Skipping digest for today. Please check API quotas.",
            )
            log_digest_run(digest_id, 0, 0, format_used, status="failed", error_message="Zero items ingested")
            return

        # 3. Deduplicate and clean
        logger.info("Deduplicating and cleaning %d items...", len(all_items))
        from processing.deduplicator import deduplicate
        from processing.cleaner import clean_and_filter
        items = deduplicate(all_items)
        items = clean_and_filter(items)

        # 4. Score with GPT-4o
        logger.info("Scoring %d items with GPT-4o...", len(items))
        from scoring.gpt_scorer import score_items
        items = score_items(items, learning_context)
        items_scored = len(items)

        # 5. Rank and flag Must-Reads
        from digest.ranker import rank_and_flag
        ranked = rank_and_flag(items)
        items_sent = len(ranked)

        # 6. Render digest HTML
        logger.info("Rendering digest (format=%s, items=%d)...", format_used, items_sent)
        from digest.formatter import render_digest
        partial_note = " ".join(partial_notes)
        html_content, subject_line = render_digest(ranked, learning_context, digest_id, partial_note)

        # 7. Send email
        logger.info("Sending digest email...")
        from delivery.resend_client import send_digest
        sent = send_digest(html_content, subject_line, recipient=learning_context.get("recipient_email"))
        if not sent:
            status = "partial"
            error_message = "Email delivery failed"

        # 8. Log run
        log_digest_run(digest_id, items_scored, items_sent, format_used, status=status, error_message=error_message)

        # 9. Precision monitoring
        logger.info("Running precision monitor...")
        from monitoring.precision_monitor import check_and_alert
        check_and_alert(learning_context)

        logger.info("Pipeline complete — digest_id=%s, items_sent=%d", digest_id, items_sent)

    except Exception as exc:
        logger.exception("Unhandled pipeline error: %s", exc)
        try:
            from storage.supabase_client import log_digest_run
            log_digest_run(digest_id, items_scored, items_sent, format_used, status="failed", error_message=str(exc))
        except Exception:
            pass
        try:
            send_alert(
                subject=f"[Digest] Pipeline failed — {date.today().isoformat()}",
                body=f"The daily digest pipeline encountered an unhandled error:\n\n{exc}\n\nPlease check the GitHub Actions log.",
            )
        except Exception:
            pass
        if force_run:
            raise  # let the Streamlit caller handle it — don't kill the server process
        sys.exit(1)


if __name__ == "__main__":
    run()
