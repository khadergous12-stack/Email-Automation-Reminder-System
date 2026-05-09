"""
main.py — Email Automation & Reminder System
CLI entry point for running the worker loop or one-shot processing.

Usage:
    python main.py                  # Dry-run mode, single tick
    python main.py --live           # Live SMTP mode, single tick
    python main.py --loop           # Dry-run loop (ticks every 15s)
    python main.py --live --loop    # Production loop
    python main.py --seed           # Seed DB from CSV files and exit
    python main.py --report         # Generate CSV report and exit
"""

import argparse
import asyncio
import datetime as dt
import logging
import os
import sys
import time
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).parent))

from src.models import init_db, get_session
from src.mailer import Mailer
from src.scheduler import run_tick
from src.utils import setup_logging, seed_from_csv, generate_report, get_stats


def parse_args():
    parser = argparse.ArgumentParser(
        description="Email Automation & Reminder System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--live", action="store_true", help="Use real SMTP (default: dry-run)")
    parser.add_argument("--loop", action="store_true", help="Run scheduler loop continuously")
    parser.add_argument("--seed", action="store_true", help="Seed DB from CSV files and exit")
    parser.add_argument("--report", action="store_true", help="Generate CSV report and exit")
    parser.add_argument("--tick", type=int, default=15, help="Loop tick interval in seconds (default 15)")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    return parser.parse_args()


def main():
    args = parse_args()
    logger = setup_logging(args.log_level)

    banner = """
╔══════════════════════════════════════════════════════╗
║    📧  Email Automation & Reminder System             ║
║    Python | SQLite | SMTP | Schedule | Pandas         ║
╚══════════════════════════════════════════════════════╝
"""
    print(banner)

    # Initialize DB
    logger.info("🗄️  Initializing database...")
    engine = init_db()
    logger.info("✅ Database ready.")

    # Seed
    if args.seed:
        session = get_session(engine)
        counts = seed_from_csv(session)
        session.close()
        logger.info(f"✅ Seeding complete: {counts}")
        return

    # Auto-seed if DB is empty
    session = get_session(engine)
    stats = get_stats(session)
    if stats["total_contacts"] == 0:
        logger.info("📂 DB is empty — auto-seeding from CSV files...")
        counts = seed_from_csv(session)
        logger.info(f"✅ Auto-seeded: {counts}")
    session.close()

    # Report only
    if args.report:
        session = get_session(engine)
        path = generate_report(session)
        session.close()
        logger.info(f"✅ Report saved: {path}")
        return

    # Build mailer
    dry_run = not args.live
    if dry_run:
        logger.info("🧪 DRY-RUN mode — no real emails will be sent.")
    else:
        smtp_user = os.getenv("SMTP_USER")
        smtp_pass = os.getenv("SMTP_PASS")
        if not smtp_user or not smtp_pass:
            logger.error("❌ SMTP_USER and SMTP_PASS must be set in environment for live mode.")
            sys.exit(1)
        logger.info(f"🚀 LIVE mode — sending via {os.getenv('SMTP_HOST', 'smtp.gmail.com')}")

    mailer = Mailer(
        host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        port=int(os.getenv("SMTP_PORT", "465")),
        username=os.getenv("SMTP_USER", ""),
        password=os.getenv("SMTP_PASS", ""),
        use_tls=True,
        dry_run=dry_run,
    )

    if args.loop:
        logger.info(f"🔄 Starting scheduler loop (tick every {args.tick}s). Press Ctrl+C to stop.")
        try:
            while True:
                now = dt.datetime.utcnow()
                logger.info(f"⏰ Tick at {now.strftime('%Y-%m-%d %H:%M:%S')} UTC")
                results = run_tick(mailer, now)
                logger.info(
                    f"   📬 Planned={results.get('planned',0)} | "
                    f"Sent={results.get('sent',0)} | "
                    f"Failed={results.get('failed',0)} | "
                    f"Skipped={results.get('skipped_unsubscribed',0)}"
                )
                time.sleep(args.tick)
        except KeyboardInterrupt:
            logger.info("🛑 Scheduler stopped by user.")
    else:
        # Single tick
        now = dt.datetime.utcnow()
        logger.info(f"⏰ Running single tick at {now.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        results = run_tick(mailer, now)
        logger.info(
            f"✅ Done — Planned={results.get('planned',0)} | "
            f"Sent={results.get('sent',0)} | "
            f"Failed={results.get('failed',0)}"
        )

        # Auto-generate report
        session = get_session(engine)
        path = generate_report(session)
        session.close()
        logger.info(f"📊 Report: {path}")


if __name__ == "__main__":
    main()
