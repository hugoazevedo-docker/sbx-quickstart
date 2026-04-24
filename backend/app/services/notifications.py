"""
Notification service for DevBoard.

Sends email to the issue reporter when an issue status changes.
SMTP config is read from environment variables: SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS.
"""

import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Optional

logger = logging.getLogger(__name__)


async def send_status_change_notification(
    issue_id: int,
    issue_title: str,
    old_status: str,
    new_status: str,
    assignee_email: Optional[str] = None,
    reporter_email: Optional[str] = None,
) -> None:
    """Send an email to the issue reporter when the issue status changes."""
    logger.info(
        "[NOTIFY] Issue #%d ('%s') changed: %s → %s | assignee=%s reporter=%s",
        issue_id,
        issue_title,
        old_status,
        new_status,
        assignee_email or "unassigned",
        reporter_email or "unknown",
    )

    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")

    if not smtp_host or not smtp_user or not smtp_pass:
        logger.warning(
            "SMTP not configured (SMTP_HOST/SMTP_USER/SMTP_PASS missing) — "
            "skipping notification for issue #%d",
            issue_id,
        )
        return

    if not reporter_email:
        logger.warning(
            "No reporter email for issue #%d — skipping notification", issue_id
        )
        return

    base_url = os.environ.get("APP_BASE_URL", "http://localhost:3000")
    issue_link = f"{base_url}/issues/{issue_id}"

    body = (
        f"The status of issue '{issue_title}' (#{issue_id}) has changed.\n\n"
        f"  Old status: {old_status}\n"
        f"  New status: {new_status}\n\n"
        f"View the issue: {issue_link}\n"
    )

    msg = EmailMessage()
    msg["Subject"] = f"[DevBoard] Issue #{issue_id} status changed to {new_status}"
    msg["From"] = smtp_user
    msg["To"] = reporter_email
    msg.set_content(body)

    try:
        with smtplib.SMTP(smtp_host, smtp_port) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(smtp_user, smtp_pass)
            smtp.send_message(msg)
        logger.info("Notification sent to %s for issue #%d", reporter_email, issue_id)
    except Exception as exc:
        logger.error("Failed to send notification for issue #%d: %s", issue_id, exc)
