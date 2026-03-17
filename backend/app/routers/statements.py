import datetime as _dt
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Statement
from app.schemas import SiteStats, StatementOut, StatementsPage

router = APIRouter(prefix="/api", tags=["statements"])


@router.get("/statements", response_model=StatementsPage)
def list_statements(
    search: Optional[str] = Query(None),
    speaker: Optional[list[str]] = Query(None),
    date_from: Optional[_dt.date] = Query(None),
    date_to: Optional[_dt.date] = Query(None),
    min_safety_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    max_safety_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    tags: Optional[list[str]] = Query(None),
    tagged_only: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    sort_by: str = Query("date"),
    sort_dir: str = Query("desc"),
    db: Session = Depends(get_db),
):
    q = db.query(Statement)

    if search:
        term = f"%{search}%"
        q = q.filter(
            or_(
                Statement.quote_en.ilike(term),
                Statement.speaker.ilike(term),
                Statement.venue_event.ilike(term),
            )
        )

    if speaker:
        q = q.filter(Statement.speaker.in_(speaker))

    if date_from:
        q = q.filter(Statement.date >= date_from)

    if date_to:
        q = q.filter(Statement.date <= date_to)

    if min_safety_score is not None:
        q = q.filter(Statement.ai_safety_score >= min_safety_score)

    if max_safety_score is not None:
        q = q.filter(Statement.ai_safety_score <= max_safety_score)

    if tagged_only:
        q = q.filter(Statement.tagged_at.isnot(None))

    # Tag filtering (JSON contains — simple LIKE for SQLite)
    if tags:
        for tag in tags:
            q = q.filter(Statement.topic_tags.like(f'%"{tag}"%'))

    total = q.count()

    sort_col = getattr(Statement, sort_by, Statement.date)
    if sort_dir == "asc":
        q = q.order_by(sort_col.asc().nullslast())
    else:
        q = q.order_by(sort_col.desc().nullslast())

    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return StatementsPage(
        total=total,
        page=page,
        page_size=page_size,
        items=[StatementOut.model_validate(s) for s in items],
    )


@router.get("/statements/{statement_id}", response_model=StatementOut)
def get_statement(statement_id: int, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    return StatementOut.model_validate(stmt)


@router.get("/speakers")
def list_speakers(db: Session = Depends(get_db)):
    rows = db.query(Statement.speaker).distinct().order_by(Statement.speaker).all()
    return [r[0] for r in rows]


@router.get("/tags")
def list_tags(db: Session = Depends(get_db)):
    rows = db.query(Statement.topic_tags).all()
    tags: set[str] = set()
    for (tag_json,) in rows:
        if isinstance(tag_json, list):
            tags.update(tag_json)
    return sorted(tags)


@router.get("/stats", response_model=SiteStats)
def get_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(Statement.id)).scalar()
    tagged = db.query(func.count(Statement.id)).filter(Statement.tagged_at.isnot(None)).scalar()
    avg_score = db.query(func.avg(Statement.ai_safety_score)).scalar()

    # Top 10 speakers
    top_speakers = (
        db.query(Statement.speaker, func.count(Statement.id).label("count"))
        .group_by(Statement.speaker)
        .order_by(func.count(Statement.id).desc())
        .limit(10)
        .all()
    )

    # Score buckets: 0-0.2, 0.2-0.4, 0.4-0.6, 0.6-0.8, 0.8-1.0
    distribution = {}
    for label, lo, hi in [
        ("0.0-0.2", 0.0, 0.2),
        ("0.2-0.4", 0.2, 0.4),
        ("0.4-0.6", 0.4, 0.6),
        ("0.6-0.8", 0.6, 0.8),
        ("0.8-1.0", 0.8, 1.01),
    ]:
        count = (
            db.query(func.count(Statement.id))
            .filter(Statement.ai_safety_score >= lo, Statement.ai_safety_score < hi)
            .scalar()
        )
        distribution[label] = count

    return SiteStats(
        total_statements=total,
        tagged_statements=tagged,
        avg_safety_score=round(avg_score, 3) if avg_score else None,
        top_speakers=[{"speaker": s, "count": c} for s, c in top_speakers],
        safety_score_distribution=distribution,
    )
