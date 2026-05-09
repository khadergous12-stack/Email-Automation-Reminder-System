"""
models.py — SQLAlchemy ORM models + SQLite schema initialization
Tables: contacts, templates, campaigns, reminders, messages
"""

from sqlalchemy import (
    create_engine, Column, String, Boolean, Text,
    DateTime, ForeignKey, Index, event
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from datetime import datetime
import uuid
import os

Base = declarative_base()

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "db", "email.db")
DB_URL = f"sqlite:///{DB_PATH}"


def _new_id():
    return str(uuid.uuid4())


class Contact(Base):
    __tablename__ = "contacts"

    id = Column(String, primary_key=True, default=_new_id)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    timezone = Column(String, default="Asia/Kolkata")
    unsubscribed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    reminders = relationship("Reminder", back_populates="contact")
    messages = relationship("Message", back_populates="contact")

    def __repr__(self):
        return f"<Contact {self.name} <{self.email}>>"


class Template(Base):
    __tablename__ = "templates"

    id = Column(String, primary_key=True, default=_new_id)
    name = Column(String, unique=True, nullable=False)
    subject = Column(String, nullable=False)
    body_md = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    campaigns = relationship("Campaign", back_populates="template")

    def __repr__(self):
        return f"<Template {self.name}>"


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True, default=_new_id)
    name = Column(String, nullable=False)
    template_id = Column(String, ForeignKey("templates.id"), nullable=False)
    sender_name = Column(String, nullable=False)
    sender_email = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    template = relationship("Template", back_populates="campaigns")
    reminders = relationship("Reminder", back_populates="campaign")
    messages = relationship("Message", back_populates="campaign")

    def __repr__(self):
        return f"<Campaign {self.name}>"


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(String, primary_key=True, default=_new_id)
    title = Column(String, nullable=False)
    contact_id = Column(String, ForeignKey("contacts.id"), nullable=False)
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    start_at_utc = Column(DateTime, nullable=False)
    rrule = Column(String, nullable=True)       # RFC 5545 RRULE string
    active = Column(Boolean, default=True)
    last_fired_at_utc = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    contact = relationship("Contact", back_populates="reminders")
    campaign = relationship("Campaign", back_populates="reminders")

    def __repr__(self):
        return f"<Reminder '{self.title}' for {self.contact_id}>"


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=_new_id)
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    contact_id = Column(String, ForeignKey("contacts.id"), nullable=False)
    reminder_id = Column(String, ForeignKey("reminders.id"), nullable=True)
    scheduled_at_utc = Column(DateTime, nullable=False)
    sent_at_utc = Column(DateTime, nullable=True)
    provider_msg_id = Column(String, nullable=True)
    status = Column(String, default="scheduled")  # scheduled|sent|failed|bounced|opened|clicked
    subject = Column(String, nullable=True)
    body_rendered_html = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    dry_run = Column(Boolean, default=True)

    contact = relationship("Contact", back_populates="messages")
    campaign = relationship("Campaign", back_populates="messages")

    def __repr__(self):
        return f"<Message {self.id[:8]} status={self.status}>"


# Indexes for performance
Index("idx_messages_sched_status", Message.scheduled_at_utc, Message.status)
Index("idx_reminders_active", Reminder.active)


def get_engine(db_url: str = DB_URL):
    """Create and return SQLAlchemy engine."""
    os.makedirs(os.path.dirname(db_url.replace("sqlite:///", "")), exist_ok=True)
    engine = create_engine(db_url, echo=False, future=True)
    # Enable WAL mode for better concurrent reads
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, _):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    return engine


def init_db(engine=None):
    """Create all tables if they don't exist."""
    if engine is None:
        engine = get_engine()
    Base.metadata.create_all(engine)
    return engine


def get_session(engine=None):
    """Return a new SQLAlchemy session."""
    if engine is None:
        engine = get_engine()
    Session = sessionmaker(bind=engine)
    return Session()
