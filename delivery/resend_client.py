import logging

import resend

import config

logger = logging.getLogger(__name__)

resend.api_key = config.RESEND_API_KEY


def send_digest(html_content: str, subject: str, recipient: str | None = None) -> bool:
    """Send the digest email. Returns True on success, False on failure.
    `recipient` overrides the RECIPIENT_EMAIL env var when provided."""
    to = [recipient or config.RECIPIENT_EMAIL]
    for attempt in range(2):
        try:
            email = resend.Emails.send({
                "from": config.SENDER_EMAIL,
                "to": to,
                "subject": subject,
                "html": html_content,
            })
            logger.info("Digest email sent (id=%s)", email.get("id"))
            return True
        except Exception as exc:
            logger.warning("Email send attempt %d failed: %s", attempt + 1, exc)
    logger.error("Failed to send digest email after 2 attempts")
    return False


def send_alert(subject: str, body: str) -> None:
    """Send a plain-text alert email (used for precision alerts and pipeline errors)."""
    try:
        resend.Emails.send({
            "from": config.SENDER_EMAIL,
            "to": [config.RECIPIENT_EMAIL],
            "subject": subject,
            "text": body,
        })
    except Exception as exc:
        logger.error("Failed to send alert email: %s", exc)
