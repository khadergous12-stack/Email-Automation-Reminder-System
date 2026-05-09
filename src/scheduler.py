"""
scheduler.py — Reminder scheduling engine with RRULE support
Plans next message fires from reminders and dispatches due emails.
"""

import logging
import datetime as dt
import uuid
from typing import Optional

import pytz
from dateutil.rrule import rrulestr

from .models import Contact, Template, Campaign, Reminder, Message, get_session, init_db
from .mailer import Mailer
from .renderer import render_email

logger = logging.getLogger(__name__)
UTC = pytz.UTC


def _parse_utc(d) -> Optional[dt.datetime]:
    """Ensure a datetime is UTC-aware."""
    if d is None:
        return None
    if isinstance(d, str):
        d = dt.datetime.fromisoformat(d)
    if d.tzinfo is None:
        d = UTC.localize(d)
    return d


def plan_next_fires(session, now_utc: dt.datetime, lookahead_minutes: int = 2) -> int:
    """
    Scan active reminders and create scheduled Message rows for any fires due within lookahead window.

    Returns:
        Number of messages planned.
    """
    now_utc = _parse_utc(now_utc)
    window = now_utc + dt.timedelta(minutes=lookahead_minutes)
    planned = 0

    reminders = session.query(Reminder).filter(Reminder.active == True).all()

    for r in reminders:
        start = _parse_utc(r.start_at_utc)
        last = _parse_utc(r.last_fired_at_utc)
        next_fire = None

        if r.rrule:
            try:
                rule = rrulestr(r.rrule, dtstart=start, ignoretz=False)
                next_fire = rule.after(last or (start - dt.timedelta(seconds=1)), inc=True)
                if next_fire and next_fire.tzinfo is None:
                    next_fire = UTC.localize(next_fire)
            except Exception as e:
                logger.error(f"[Scheduler] Bad RRULE for reminder {r.id}: {e}")
                continue
        else:
            # One-off: only fire once, if not already fired
            if last is None and start <= window:
                next_fire = start

        if next_fire and next_fire <= window:
            # Avoid duplicate messages for same reminder + scheduled time
            existing = session.query(Message).filter(
                Message.reminder_id == r.id,
                Message.scheduled_at_utc == next_fire.replace(tzinfo=None),
            ).first()

            if not existing:
                msg = Message(
                    id=str(uuid.uuid4()),
                    campaign_id=r.campaign_id,
                    contact_id=r.contact_id,
                    reminder_id=r.id,
                    scheduled_at_utc=next_fire.replace(tzinfo=None),
                    status="scheduled",
                )
                session.add(msg)
                r.last_fired_at_utc = now_utc.replace(tzinfo=None)
                planned += 1
                logger.info(f"[Scheduler] Planned message for reminder '{r.title}' → contact {r.contact_id} at {next_fire}")

    session.commit()
    return planned


def dispatch_due(session, mailer: Mailer, now_utc: dt.datetime) -> dict:
    """
    Find all 'scheduled' messages due now, render them, and send.

    Returns:
        dict with keys: sent, failed, skipped_unsubscribed
    """
    now_utc = _parse_utc(now_utc)
    now_naive = now_utc.replace(tzinfo=None)

    due_messages = (
        session.query(Message)
        .filter(Message.status == "scheduled", Message.scheduled_at_utc <= now_naive)
        .all()
    )

    results = {"sent": 0, "failed": 0, "skipped_unsubscribed": 0}

    for msg in due_messages:
        contact = session.get(Contact, msg.contact_id)
        campaign = session.get(Campaign, msg.campaign_id)

        if not contact or not campaign:
            msg.status = "failed"
            msg.error = "Missing contact or campaign record."
            session.commit()
            results["failed"] += 1
            continue

        # Respect unsubscribe flag
        if contact.unsubscribed:
            msg.status = "failed"
            msg.error = "Contact unsubscribed."
            logger.info(f"[Dispatch] Skipped {contact.email} — unsubscribed.")
            session.commit()
            results["skipped_unsubscribed"] += 1
            continue

        template = session.get(Template, campaign.template_id)
        if not template:
            msg.status = "failed"
            msg.error = "Missing template."
            session.commit()
            results["failed"] += 1
            continue

        # Get reminder title if available
        reminder = session.get(Reminder, msg.reminder_id) if msg.reminder_id else None
        context = {
            "name": contact.name,
            "email": contact.email,
            "reminder_title": reminder.title if reminder else "Reminder",
        }

        try:
            subject, html = render_email(template.subject, template.body_md, context)
        except Exception as e:
            msg.status = "failed"
            msg.error = f"Render error: {e}"
            session.commit()
            results["failed"] += 1
            continue

        # Send
        result = mailer.send_html(
            from_name=campaign.sender_name,
            from_email=campaign.sender_email,
            to_email=contact.email,
            subject=subject,
            html=html,
        )

        msg.subject = subject
        msg.body_rendered_html = html
        msg.dry_run = mailer.dry_run

        if result["ok"]:
            msg.status = "sent"
            msg.sent_at_utc = now_naive
            msg.provider_msg_id = result.get("provider_msg_id")
            results["sent"] += 1
            logger.info(f"[Dispatch] ✅ Sent to {contact.email} | '{subject}'")
        else:
            msg.status = "failed"
            msg.error = result.get("error")
            results["failed"] += 1
            logger.error(f"[Dispatch] ❌ Failed to {contact.email}: {msg.error}")

        session.commit()

    return results


def run_tick(mailer: Mailer, now_utc: Optional[dt.datetime] = None) -> dict:
    """
    Single scheduler tick: plan fires + dispatch due messages.
    Called every N seconds by the worker loop or Streamlit dashboard.
    """
    if now_utc is None:
        now_utc = dt.datetime.utcnow()

    session = get_session()
    try:
        planned = plan_next_fires(session, now_utc)
        dispatch_results = dispatch_due(session, mailer, now_utc)
        dispatch_results["planned"] = planned
        return dispatch_results
    finally:
        session.close()
