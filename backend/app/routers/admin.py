"""Admin endpoints: scrape trigger, scrape status, bulk import, delete."""
import asyncio
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Statement
from app.schemas import StatementCreate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"])

_scrape_status: dict[str, Any] = {"running": False, "last_run": None, "last_result": None}


def require_admin(x_admin_key: str = Header(...)):
    settings = get_settings()
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=403, detail="Invalid admin key")


async def _run_scrape_bg():
    _scrape_status["running"] = True
    try:
        from app.scraper.runner import run_all_scrapers_sync
        result = await asyncio.get_event_loop().run_in_executor(None, run_all_scrapers_sync)
        _scrape_status["last_result"] = result
        _scrape_status["last_run"] = datetime.utcnow().isoformat()
        logger.info(f"Background scrape complete: {result}")
    except Exception as e:
        logger.error(f"Background scrape failed: {e}")
        _scrape_status["last_result"] = {"error": str(e)}
    finally:
        _scrape_status["running"] = False


@router.post("/scrape/trigger")
async def trigger_scrape(
    background_tasks: BackgroundTasks,
    _: None = Depends(require_admin),
):
    """Kick off a scrape in the background. Check /scrape/status for progress."""
    if _scrape_status["running"]:
        return {"status": "already_running"}
    background_tasks.add_task(_run_scrape_bg)
    return {"status": "scrape started"}


@router.get("/scrape/status")
def scrape_status(_: None = Depends(require_admin)):
    """Check status of most recent scrape run."""
    return _scrape_status


@router.post("/import")
def bulk_import(
    statements: list[StatementCreate],
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    """Bulk upsert validated statements (used by sync_db.py script)."""
    inserted = updated = errors = 0
    for s in statements:
        try:
            data = s.model_dump(exclude_unset=False)
            existing = db.query(Statement).filter(Statement.source_url == data["source_url"]).first()
            if existing:
                for k, v in data.items():
                    if hasattr(existing, k) and v is not None:
                        setattr(existing, k, v)
                updated += 1
            else:
                stmt = Statement(**{k: v for k, v in data.items() if hasattr(Statement, k)})
                db.add(stmt)
                inserted += 1
        except Exception as e:
            logger.warning(f"Import row failed: {e}")
            errors += 1
    db.commit()
    return {"inserted": inserted, "updated": updated, "errors": errors}


@router.delete("/statements/{statement_id}")
def delete_statement(
    statement_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    """Delete a single statement by ID."""
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    db.delete(stmt)
    db.commit()
    return {"deleted": statement_id}
