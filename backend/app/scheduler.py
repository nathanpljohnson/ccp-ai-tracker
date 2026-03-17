"""APScheduler configuration for periodic scraping."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import get_settings

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _scrape_job():
    from app.scraper.runner import run_all_scrapers_sync
    logger.info("Scheduled scrape starting...")
    try:
        summary = run_all_scrapers_sync()
        logger.info(f"Scheduled scrape complete: {summary}")
    except Exception as e:
        logger.error(f"Scheduled scrape failed: {e}")


def start_scheduler():
    global _scheduler
    settings = get_settings()
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _scrape_job,
        trigger=CronTrigger(hour=settings.scrape_cron_hour, minute=0),
        id="daily_scrape",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(f"Scheduler started. Daily scrape at {settings.scrape_cron_hour}:00 UTC")


def stop_scheduler():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown()
        _scheduler = None
