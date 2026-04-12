"""
Email client using Resend.
"""

import logging
import resend

from service.config import get_settings

logger = logging.getLogger("strobee.email")


def send_email(to: list[str], subject: str, html: str) -> bool:
    """Send an HTML email via Resend. Returns True on success."""
    settings = get_settings()
    if not settings.resend_api_key:
        logger.warning("Resend API key not set — skipping email")
        return False

    resend.api_key = settings.resend_api_key

    try:
        resend.Emails.send({
            "from": settings.report_from_email,
            "to": to,
            "subject": subject,
            "html": html,
        })
        logger.info(f"Email sent to {to}: {subject}")
        return True
    except Exception as e:
        logger.error(f"Email send failed: {e}")
        return False
