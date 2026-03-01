import logging

import config
from storage import supabase_client
from delivery.resend_client import send_alert

logger = logging.getLogger(__name__)


def check_and_alert(learning_context: dict) -> None:
    """Check rolling precision over the last PRECISION_WINDOW_DAYS days.
    If below PRECISION_THRESHOLD, send an alert email prompting the user to review their context."""
    precision = supabase_client.get_recent_precision(days=config.PRECISION_WINDOW_DAYS)
    if precision is None:
        logger.info("Not enough feedback data yet to compute precision — skipping alert check")
        return

    logger.info("Current %d-day precision: %.0f%%", config.PRECISION_WINDOW_DAYS, precision * 100)

    if precision < config.PRECISION_THRESHOLD:
        days_since_update = _days_since_last_context_update(learning_context)
        send_alert(
            subject=f"[Digest] Low precision alert — {int(precision * 100)}% useful items",
            body=(
                f"Your digest precision has dropped to {int(precision * 100)}% over the last "
                f"{config.PRECISION_WINDOW_DAYS} days (threshold: {int(config.PRECISION_THRESHOLD * 100)}%).\n\n"
                f"This usually means your Learning Context is out of date.\n\n"
                f"Last context update: {days_since_update} days ago.\n\n"
                f"Please review and update your Learning Context:\n{config.FEEDBACK_BASE_URL}/update\n\n"
                "Things to check:\n"
                "  • Are your learning goals still current?\n"
                "  • Does the project context reflect what you're building now?\n"
                "  • Are your skill levels still accurate?\n"
            ),
        )
        logger.warning("Precision alert sent (%.0f%% < %.0f%%)", precision * 100, config.PRECISION_THRESHOLD * 100)


def _days_since_last_context_update(learning_context: dict) -> int:
    from datetime import datetime, timezone
    last_updated = learning_context.get("last_updated")
    if not last_updated:
        return 0
    try:
        ts = datetime.fromisoformat(last_updated.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - ts
        return delta.days
    except Exception:
        return 0
