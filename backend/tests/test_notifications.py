"""Unit tests for the email notification service."""

import asyncio
from unittest.mock import MagicMock, patch

import pytest

from app.services.notifications import send_status_change_notification


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def smtp_env(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "noreply@example.com")
    monkeypatch.setenv("SMTP_PASS", "secret")


def _make_smtp_mock():
    instance = MagicMock()
    instance.__enter__ = MagicMock(return_value=instance)
    instance.__exit__ = MagicMock(return_value=False)
    cls = MagicMock(return_value=instance)
    return cls, instance


def test_send_message_called_with_reporter_email():
    smtp_cls, smtp_instance = _make_smtp_mock()

    with patch("app.services.notifications.smtplib.SMTP", smtp_cls):
        _run(
            send_status_change_notification(
                issue_id=1,
                issue_title="Login fails",
                old_status="open",
                new_status="in_progress",
                reporter_email="reporter@example.com",
            )
        )

    smtp_instance.send_message.assert_called_once()
    msg = smtp_instance.send_message.call_args[0][0]
    assert msg["To"] == "reporter@example.com"
    assert "in_progress" in msg["Subject"]
    assert "#1" in msg["Subject"]
    body = msg.get_content()
    assert "Login fails" in body
    assert "open" in body
    assert "in_progress" in body


def test_email_body_contains_link():
    smtp_cls, smtp_instance = _make_smtp_mock()

    with patch("app.services.notifications.smtplib.SMTP", smtp_cls):
        _run(
            send_status_change_notification(
                issue_id=42,
                issue_title="Crash on save",
                old_status="open",
                new_status="closed",
                reporter_email="reporter@example.com",
            )
        )

    msg = smtp_instance.send_message.call_args[0][0]
    assert "/issues/42" in msg.get_content()


def test_missing_smtp_config_does_not_call_smtp(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASS", raising=False)

    with patch("app.services.notifications.smtplib.SMTP") as mock_smtp:
        _run(
            send_status_change_notification(
                issue_id=2,
                issue_title="Bug",
                old_status="open",
                new_status="closed",
                reporter_email="reporter@example.com",
            )
        )

    mock_smtp.assert_not_called()


def test_missing_reporter_email_does_not_call_smtp():
    with patch("app.services.notifications.smtplib.SMTP") as mock_smtp:
        _run(
            send_status_change_notification(
                issue_id=3,
                issue_title="Bug",
                old_status="open",
                new_status="closed",
                reporter_email=None,
            )
        )

    mock_smtp.assert_not_called()


def test_smtp_error_is_caught_and_does_not_raise():
    smtp_cls, smtp_instance = _make_smtp_mock()
    smtp_instance.send_message.side_effect = OSError("connection refused")

    with patch("app.services.notifications.smtplib.SMTP", smtp_cls):
        # Should not raise
        _run(
            send_status_change_notification(
                issue_id=4,
                issue_title="Bug",
                old_status="open",
                new_status="closed",
                reporter_email="reporter@example.com",
            )
        )
