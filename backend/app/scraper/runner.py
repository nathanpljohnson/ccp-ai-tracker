"""Orchestrates all scrapers and persists results to the database."""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Statement
from app.scraper.base import RawStatement
from app.scraper.cset import CsetScraper
from app.scraper.digichina import DigiChinaScraper
from app.scraper.global_times import GlobalTimesScraper
from app.scraper.gov_cn import GovCnScraper
from app.scraper.peoples_daily import PeoplesDailyScraper
from app.scraper.xinhua import XinhuaScraper

logger = logging.getLogger(__name__)

SCRAPERS = [
    XinhuaScraper,
    PeoplesDailyScraper,
    GlobalTimesScraper,
    GovCnScraper,
    DigiChinaScraper,
    CsetScraper,
]


STRONG_AI_KEYWORDS = [
    "artificial intelligence", "machine learning", "large language model",
    "generative ai", "ai governance", "ai development", "ai safety",
    "ai regulation", "ai policy", "deep learning", "neural network",
    "algorithm", "automation", "人工智能", "大模型",
]


def _is_relevant(raw: RawStatement) -> bool:
    """Final gate: ensure quote actually discusses AI before saving."""
    text = (raw.quote_en or "").lower()
    # Must be a meaningful sentence (not an image caption)
    if len(text) < 80:
        return False
    return any(kw in text for kw in STRONG_AI_KEYWORDS)


def _save_statements(db: Session, raw_statements: list[RawStatement]) -> tuple[int, int, int]:
    inserted = 0
    skipped = 0
    filtered = 0
    for raw in raw_statements:
        if not _is_relevant(raw):
            filtered += 1
            continue
        existing = db.query(Statement).filter(Statement.source_url == raw.source_url).first()
        if existing:
            skipped += 1
            continue
        stmt = Statement(
            speaker=raw.speaker,
            role=raw.role,
            organization=raw.organization,
            date=raw.date,
            venue_event=raw.venue_event,
            quote_en=raw.quote_en,
            quote_zh=raw.quote_zh,
            translation_source=raw.translation_source,
            source_url=raw.source_url,
            topic_tags=raw.topic_tags,
            linked_policy_docs=raw.linked_policy_docs,
            scraped_at=datetime.utcnow(),
        )
        db.add(stmt)
        inserted += 1
    db.commit()
    return inserted, skipped, filtered


async def run_all_scrapers() -> dict:
    """Run all scrapers and save to DB. Returns summary."""
    summary = {}
    db = SessionLocal()
    try:
        for scraper_cls in SCRAPERS:
            name = scraper_cls.name if hasattr(scraper_cls, "name") else scraper_cls.__name__
            logger.info(f"Running scraper: {name}")
            try:
                with scraper_cls() as scraper:
                    results = scraper.scrape()
                inserted, skipped, filtered = _save_statements(db, results)
                summary[name] = {"found": len(results), "inserted": inserted, "skipped": skipped, "filtered": filtered}
                logger.info(f"[{name}] inserted={inserted} skipped={skipped} filtered={filtered}")
            except Exception as e:
                logger.error(f"[{name}] Scraper failed: {e}")
                summary[name] = {"error": str(e)}
    finally:
        db.close()
    return summary


def run_all_scrapers_sync() -> dict:
    """Synchronous version for use in APScheduler."""
    import asyncio
    return asyncio.run(run_all_scrapers())
