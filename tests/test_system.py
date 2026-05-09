"""
tests/test_system.py — Unit tests for Email Automation & Reminder System
Run: pytest tests/ -v
"""

import sys
import os
import datetime as dt
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from src.renderer import render_email, preview_text
from src.mailer import Mailer
from src.models import (
    Contact, Template, Campaign, Reminder, Message,
    init_db, get_session,
)
from src.scheduler import plan_next_fires, dispatch_due
from src.utils import get_stats


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def db_session():
    """In-memory SQLite for testing."""
    engine = init_db("sqlite:///:memory:")
    session = get_session(engine)
    yield session
    session.close()


@pytest.fixture(scope="module")
def sample_data(db_session):
    """Seed minimal test data."""
    contact = Contact(id="test-c1", name="Test User", email="test@example.com")
    template = Template(
        id="test-t1", name="Test Template",
        subject="Hello {{name}}",
        body_md="Hi {{name}},\n\nReminder: **{{reminder_title}}**\n\nThanks.",
        created_at=dt.datetime.utcnow(),
    )
    campaign = Campaign(
        id="test-camp1", name="Test Campaign",
        template_id="test-t1",
        sender_name="Test Sender", sender_email="sender@example.com",
        created_at=dt.datetime.utcnow(),
    )
    db_session.add_all([contact, template, campaign])
    db_session.commit()
    return {"contact": contact, "template": template, "campaign": campaign}


# ─── Renderer Tests ──────────────────────────────────────────────────────────

class TestRenderer:
    def test_basic_render(self):
        subject, html = render_email(
            "Hello {{name}}",
            "Hi {{name}}, your meeting is at **7 PM**.",
            {"name": "Arjun", "email": "arjun@test.com", "reminder_title": "Standup"},
        )
        assert "Arjun" in subject
        assert "Arjun" in html
        assert "<strong>" in html or "7 PM" in html

    def test_missing_variable_raises(self):
        from jinja2 import UndefinedError
        with pytest.raises(UndefinedError):
            render_email(
                "Hello {{name}}",
                "Hi {{name}}, date: {{missing_var}}",
                {"name": "Test"},
            )

    def test_preview_text(self):
        preview = preview_text(
            "Hi {{name}}, this is a **long** reminder message.",
            {"name": "Arjun"},
            max_chars=30,
        )
        assert "Arjun" in preview
        assert len(preview) <= 33  # 30 + "..."

    def test_html_structure(self):
        _, html = render_email(
            "Subject",
            "# Header\n\nBody paragraph with **bold**.",
            {"name": "Test", "email": "t@t.com", "reminder_title": "R"},
        )
        assert "<!DOCTYPE html>" in html
        assert "<body>" in html
        assert "STOP" in html  # unsubscribe footer


# ─── Mailer Tests ────────────────────────────────────────────────────────────

class TestMailer:
    def test_dry_run_always_succeeds(self):
        mailer = Mailer(dry_run=True)
        result = mailer.send_html(
            "Sender", "sender@test.com",
            "recipient@test.com",
            "Test Subject",
            "<p>Test body</p>",
        )
        assert result["ok"] is True
        assert result["provider_msg_id"] is not None
        assert "dry-run" in result["provider_msg_id"]

    def test_dry_run_returns_no_error(self):
        mailer = Mailer(dry_run=True)
        result = mailer.send_html("S", "s@t.com", "r@t.com", "Sub", "<p>hi</p>")
        assert result["error"] is None


# ─── Scheduler Tests ─────────────────────────────────────────────────────────

class TestScheduler:
    def test_plan_one_off_reminder(self, db_session, sample_data):
        # Create a reminder due in the past (should be picked up)
        past = dt.datetime.utcnow() - dt.timedelta(minutes=5)
        reminder = Reminder(
            id=str(uuid.uuid4()),
            title="Test Oneoff",
            contact_id=sample_data["contact"].id,
            campaign_id=sample_data["campaign"].id,
            start_at_utc=past,
            active=True,
        )
        db_session.add(reminder)
        db_session.commit()

        now = dt.datetime.utcnow()
        planned = plan_next_fires(db_session, now, lookahead_minutes=10)
        assert planned >= 1

    def test_dispatch_due_dry_run(self, db_session, sample_data):
        mailer = Mailer(dry_run=True)
        now = dt.datetime.utcnow()
        results = dispatch_due(db_session, mailer, now)
        assert "sent" in results
        assert "failed" in results
        assert isinstance(results["sent"], int)

    def test_rrule_expansion(self):
        """RRULE next occurrence calculation."""
        from dateutil.rrule import rrulestr
        import pytz

        start = dt.datetime(2025, 8, 4, 9, 0, tzinfo=pytz.UTC)
        rule = rrulestr("FREQ=WEEKLY;BYDAY=MO", dtstart=start)
        occurrences = list(rule[:5])
        assert len(occurrences) == 5
        # All should be Mondays (weekday 0)
        for occ in occurrences:
            assert occ.weekday() == 0

    def test_unsubscribed_contact_skipped(self, db_session, sample_data):
        # Mark contact as unsubscribed
        contact = db_session.get(Contact, sample_data["contact"].id)
        contact.unsubscribed = True
        db_session.commit()

        # Add a scheduled message for them
        msg = Message(
            id=str(uuid.uuid4()),
            campaign_id=sample_data["campaign"].id,
            contact_id=contact.id,
            scheduled_at_utc=dt.datetime.utcnow() - dt.timedelta(minutes=1),
            status="scheduled",
        )
        db_session.add(msg)
        db_session.commit()

        mailer = Mailer(dry_run=True)
        results = dispatch_due(db_session, mailer, dt.datetime.utcnow())
        assert results["skipped_unsubscribed"] >= 1

        # Re-subscribe for other tests
        contact.unsubscribed = False
        db_session.commit()


# ─── Stats Tests ─────────────────────────────────────────────────────────────

class TestUtils:
    def test_get_stats_returns_dict(self, db_session):
        stats = get_stats(db_session)
        assert isinstance(stats, dict)
        for key in ["total_contacts", "sent", "failed", "scheduled", "delivery_rate"]:
            assert key in stats

    def test_delivery_rate_range(self, db_session):
        stats = get_stats(db_session)
        assert 0.0 <= stats["delivery_rate"] <= 100.0
