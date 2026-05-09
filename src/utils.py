"""
utils.py — Utility functions for logging, CSV I/O, reporting, and data seeding
"""

import csv
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

BASE_DIR = Path(__file__).parent.parent
LOGS_DIR = BASE_DIR / "logs"
OUTPUTS_DIR = BASE_DIR / "outputs"
DATA_DIR = BASE_DIR / "data"

# Ensure dirs exist
LOGS_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)


# ─── Logging Setup ────────────────────────────────────────────────────────────

def setup_logging(log_level: str = "INFO", log_to_file: bool = True) -> logging.Logger:
    """Configure root logger with console + optional file output."""
    level = getattr(logging, log_level.upper(), logging.INFO)

    handlers = [logging.StreamHandler(sys.stdout)]
    if log_to_file:
        log_file = LOGS_DIR / f"run_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.log"
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
    )
    return logging.getLogger()


# ─── CSV Report Generation ─────────────────────────────────────────────────────

def generate_report(session, output_path: Optional[str] = None) -> str:
    """
    Generate a CSV report of all messages with status.
    Returns path to the saved CSV file.
    """
    from .models import Message, Contact, Campaign

    if output_path is None:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUTS_DIR / f"email_report_{ts}.csv")

    rows = []
    messages = session.query(Message).all()

    for msg in messages:
        contact = session.get(Contact, msg.contact_id)
        campaign = session.get(Campaign, msg.campaign_id)
        rows.append({
            "message_id": msg.id,
            "contact_name": contact.name if contact else "Unknown",
            "contact_email": contact.email if contact else "Unknown",
            "campaign_name": campaign.name if campaign else "Unknown",
            "subject": msg.subject or "",
            "status": msg.status,
            "scheduled_at_utc": msg.scheduled_at_utc,
            "sent_at_utc": msg.sent_at_utc or "",
            "provider_msg_id": msg.provider_msg_id or "",
            "dry_run": msg.dry_run,
            "error": msg.error or "",
        })

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    logging.getLogger(__name__).info(f"📊 Report saved → {output_path}")
    return output_path


# ─── CSV Seeder ────────────────────────────────────────────────────────────────

def seed_from_csv(session) -> dict:
    """
    Seed contacts, templates, campaigns, and reminders from CSV/JSON data files.
    Skips records that already exist (idempotent).
    """
    from .models import Contact, Template, Campaign, Reminder

    counts = {"contacts": 0, "templates": 0, "campaigns": 0, "reminders": 0}

    # Seed Contacts
    contacts_path = DATA_DIR / "contacts.csv"
    if contacts_path.exists():
        df = pd.read_csv(contacts_path)
        for _, row in df.iterrows():
            if not session.query(Contact).filter_by(email=row["email"]).first():
                session.add(Contact(
                    id=str(row["id"]),
                    name=str(row["name"]),
                    email=str(row["email"]),
                    timezone=str(row.get("timezone", "Asia/Kolkata")),
                    unsubscribed=bool(int(row.get("unsubscribed", 0))),
                ))
                counts["contacts"] += 1
        session.commit()

    # Seed Templates
    templates_path = DATA_DIR / "templates.json"
    if templates_path.exists():
        with open(templates_path, "r", encoding="utf-8") as f:
            templates = json.load(f)
        for t in templates:
            if not session.query(Template).filter_by(id=t["id"]).first():
                session.add(Template(
                    id=t["id"],
                    name=t["name"],
                    subject=t["subject"],
                    body_md=t["body_md"],
                    created_at=datetime.utcnow(),
                ))
                counts["templates"] += 1
        session.commit()

    # Seed Campaigns
    campaigns_path = DATA_DIR / "campaigns.csv"
    if campaigns_path.exists():
        df = pd.read_csv(campaigns_path)
        for _, row in df.iterrows():
            if not session.query(Campaign).filter_by(id=str(row["id"])).first():
                session.add(Campaign(
                    id=str(row["id"]),
                    name=str(row["name"]),
                    template_id=str(row["template_id"]),
                    sender_name=str(row["sender_name"]),
                    sender_email=str(row["sender_email"]),
                    created_at=datetime.utcnow(),
                ))
                counts["campaigns"] += 1
        session.commit()

    # Seed Reminders
    reminders_path = DATA_DIR / "reminders.csv"
    if reminders_path.exists():
        df = pd.read_csv(reminders_path)
        for _, row in df.iterrows():
            if not session.query(Reminder).filter_by(id=str(row["id"])).first():
                rrule_val = None
                if pd.notna(row.get("rrule")) and str(row.get("rrule", "")).strip():
                    rrule_val = str(row["rrule"]).strip()
                session.add(Reminder(
                    id=str(row["id"]),
                    title=str(row["title"]),
                    contact_id=str(row["contact_id"]),
                    campaign_id=str(row["campaign_id"]),
                    start_at_utc=datetime.fromisoformat(str(row["start_at_utc"])),
                    rrule=rrule_val,
                    active=bool(int(row.get("active", 1))),
                ))
                counts["reminders"] += 1
        session.commit()

    logging.getLogger(__name__).info(f"🌱 Seeded: {counts}")
    return counts


# ─── Stats Helper ──────────────────────────────────────────────────────────────

def get_stats(session) -> dict:
    """Return summary statistics for the dashboard."""
    from .models import Message, Contact, Reminder

    total_contacts = session.query(Contact).count()
    unsubscribed = session.query(Contact).filter(Contact.unsubscribed == True).count()
    total_reminders = session.query(Reminder).count()
    active_reminders = session.query(Reminder).filter(Reminder.active == True).count()

    total_msgs = session.query(Message).count()
    sent = session.query(Message).filter(Message.status == "sent").count()
    failed = session.query(Message).filter(Message.status == "failed").count()
    scheduled = session.query(Message).filter(Message.status == "scheduled").count()

    return {
        "total_contacts": total_contacts,
        "unsubscribed": unsubscribed,
        "active_contacts": total_contacts - unsubscribed,
        "total_reminders": total_reminders,
        "active_reminders": active_reminders,
        "total_messages": total_msgs,
        "sent": sent,
        "failed": failed,
        "scheduled": scheduled,
        "delivery_rate": round(sent / total_msgs * 100, 1) if total_msgs > 0 else 0.0,
    }


# ─── Domain Allowlist (Dev Safety) ─────────────────────────────────────────────

ALLOWED_DOMAINS_DEV = {"example.com", "test.com", "demo.com", "mailinator.com"}


def is_safe_recipient(email: str, strict: bool = True) -> bool:
    """
    In strict mode (dev/test), only allow sending to example/test domains.
    Disable strict mode in production.
    """
    if not strict:
        return True
    domain = email.split("@")[-1].lower()
    return domain in ALLOWED_DOMAINS_DEV
