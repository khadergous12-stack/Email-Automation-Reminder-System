"""
mailer.py — SMTP email sending engine with dry-run support
Supports Gmail App Passwords, TLS/STARTTLS, and safe dry-run mode for testing.
"""

import smtplib
import logging
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from email.utils import formataddr
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class Mailer:
    """
    SMTP Mailer with dry-run support.

    In dry-run mode, emails are NOT sent — they are just logged and simulated.
    This is safe for testing on GitHub without real credentials.
    """

    def __init__(
        self,
        host: str = "smtp.gmail.com",
        port: int = 465,
        username: Optional[str] = None,
        password: Optional[str] = None,
        use_tls: bool = True,
        dry_run: bool = True,
    ):
        self.host = host
        self.port = port
        self.username = username or os.getenv("SMTP_USER", "")
        self.password = password or os.getenv("SMTP_PASS", "")
        self.use_tls = use_tls
        self.dry_run = dry_run

        if self.dry_run:
            logger.info("📬 Mailer initialized in DRY-RUN mode — no real emails will be sent.")
        else:
            logger.info(f"📬 Mailer initialized — SMTP {self.host}:{self.port}")

    def send_html(
        self,
        from_name: str,
        from_email: str,
        to_email: str,
        subject: str,
        html: str,
        attachment_path: Optional[str] = None,
    ) -> dict:
        """
        Send an HTML email.

        Returns:
            dict with keys: ok (bool), provider_msg_id (str), error (str)
        """
        if self.dry_run:
            return self._simulate_send(from_name, from_email, to_email, subject)

        # Build MIME message
        msg = MIMEMultipart("alternative")
        msg["From"] = formataddr((from_name, from_email))
        msg["To"] = to_email
        msg["Subject"] = subject
        msg["Date"] = datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S +0000")

        msg.attach(MIMEText(html, "html", "utf-8"))

        # Optional attachment
        if attachment_path and os.path.exists(attachment_path):
            with open(attachment_path, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={os.path.basename(attachment_path)}",
                )
                msg.attach(part)

        try:
            if self.use_tls:
                # SSL/TLS (port 465)
                with smtplib.SMTP_SSL(self.host, self.port, timeout=10) as server:
                    server.login(self.username, self.password)
                    server.sendmail(from_email, to_email, msg.as_string())
                    provider_msg_id = msg.get("Message-ID") or f"sent-{datetime.utcnow().timestamp()}"
            else:
                # STARTTLS (port 587)
                with smtplib.SMTP(self.host, self.port, timeout=10) as server:
                    server.ehlo()
                    server.starttls()
                    server.login(self.username, self.password)
                    server.sendmail(from_email, to_email, msg.as_string())
                    provider_msg_id = msg.get("Message-ID") or f"sent-{datetime.utcnow().timestamp()}"

            logger.info(f"✅ SENT to {to_email} | Subject: {subject}")
            return {"ok": True, "provider_msg_id": provider_msg_id, "error": None}

        except smtplib.SMTPAuthenticationError:
            err = "SMTP Authentication failed. Check SMTP_USER/SMTP_PASS."
            logger.error(f"❌ AUTH ERROR to {to_email}: {err}")
            return {"ok": False, "provider_msg_id": None, "error": err}

        except smtplib.SMTPRecipientsRefused:
            err = f"Recipient refused: {to_email}"
            logger.error(f"❌ RECIPIENT ERROR: {err}")
            return {"ok": False, "provider_msg_id": None, "error": err}

        except Exception as e:
            err = str(e)
            logger.error(f"❌ SEND FAILED to {to_email}: {err}")
            return {"ok": False, "provider_msg_id": None, "error": err}

    def _simulate_send(self, from_name: str, from_email: str, to_email: str, subject: str) -> dict:
        """Simulate a send in dry-run mode."""
        fake_id = f"dry-run-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
        logger.info(
            f"[DRY-RUN] 📧 Would send → TO: {to_email} | FROM: {from_name} <{from_email}> | "
            f"SUBJECT: {subject} | ID: {fake_id}"
        )
        return {"ok": True, "provider_msg_id": fake_id, "error": None}
