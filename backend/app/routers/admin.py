"""Admin endpoints: manual scrape trigger and bulk import for sync."""
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Statement
from app.schemas import StatementCreate

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(x_admin_key: str = Header(...)):
    settings = get_settings()
    if x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=403, detail="Invalid admin key")


@router.post("/scrape/trigger")
async def trigger_scrape(_: None = Depends(require_admin)):
    """Kick off a scrape run in a background thread (fire and forget)."""
    import asyncio
    from app.scraper.runner import run_all_scrapers_sync
    loop = asyncio.get_event_loop()
    loop.run_in_executor(None, run_all_scrapers_sync)
    return {"status": "scrape started"}


@router.post("/import")
def bulk_import(
    statements: list[dict[str, Any]],
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    """Bulk upsert statements (used by local sync_db.py script)."""
    inserted = 0
    updated = 0
    for data in statements:
        existing = db.query(Statement).filter(Statement.source_url == data.get("source_url")).first()
        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            updated += 1
        else:
            stmt = Statement(**{k: v for k, v in data.items() if hasattr(Statement, k)})
            db.add(stmt)
            inserted += 1
    db.commit()
    return {"inserted": inserted, "updated": updated}
