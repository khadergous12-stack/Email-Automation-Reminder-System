"""
run_worker.py — Standalone background worker
Ticks every 15 seconds to plan + dispatch emails.

Usage:
    python run_worker.py              # Dry-run (safe default)
    python run_worker.py --live       # Real SMTP sends
"""

import sys
import os
import time
import datetime as dt
import argparse
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.models import init_db, get_session
from src.mailer import Mailer
from src.scheduler import run_tick
from src.utils import setup_logging, seed_from_csv, get_stats

def main():
    parser = argparse.ArgumentParser(description="Email Automation Background Worker")
    parser.add_argument("--live", action="store_true", help="Use real SMTP (default: dry-run)")
    parser.add_argument("--tick", type=int, default=15, help="Tick interval seconds")
    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger("worker")

    logger.info("=" * 50)
    logger.info("📧 Email Automation Worker Starting")
    logger.info(f"   Mode: {'LIVE' if args.live else 'DRY-RUN'}")
    logger.info(f"   Tick: {args.tick}s")
    logger.info("=" * 50)

    engine = init_db()
    session = get_session(engine)
    stats = get_stats(session)
    if stats["total_contacts"] == 0:
        logger.info("Auto-seeding from CSV files...")
        seed_from_csv(session)
    session.close()

    mailer = Mailer(
        host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        port=int(os.getenv("SMTP_PORT", "465")),
        username=os.getenv("SMTP_USER", ""),
        password=os.getenv("SMTP_PASS", ""),
        use_tls=True,
        dry_run=not args.live,
    )

    tick_count = 0
    try:
        while True:
            tick_count += 1
            now = dt.datetime.utcnow()
            logger.info(f"[Tick #{tick_count}] {now.strftime('%Y-%m-%d %H:%M:%S')} UTC")
            results = run_tick(mailer, now)
            logger.info(
                f"  → Planned={results.get('planned',0)} | "
                f"Sent={results.get('sent',0)} | "
                f"Failed={results.get('failed',0)} | "
                f"Skipped={results.get('skipped_unsubscribed',0)}"
            )
            time.sleep(args.tick)
    except KeyboardInterrupt:
        logger.info(f"\n🛑 Worker stopped after {tick_count} ticks.")


if __name__ == "__main__":
    main()
