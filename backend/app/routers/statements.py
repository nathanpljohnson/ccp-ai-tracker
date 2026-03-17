import csv
import datetime as _dt
import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import String, cast, func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Statement
from app.schemas import SiteStats, StatementOut, StatementsPage

router = APIRouter(prefix="/api", tags=["statements"])

SORTABLE_COLS = {"date", "speaker", "ai_safety_score", "created_at", "scraped_at"}


@router.get("/statements", response_model=StatementsPage)
def list_statements(
    search: Optional[str] = Query(None, max_length=200),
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
    # Whitelist sort column to prevent injection
    if sort_by not in SORTABLE_COLS:
        sort_by = "date"
    if sort_dir not in ("asc", "desc"):
        sort_dir = "desc"

    q = db.query(Statement)

    if search:
        term = f"%{search}%"
        q = q.filter(
            or_(
                Statement.quote_en.ilike(term),
                Statement.quote_zh.ilike(term),
                Statement.speaker.ilike(term),
                Statement.venue_event.ilike(term),
                Statement.organization.ilike(term),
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

    # Safe tag filtering: cast JSONEncodedList column to plain Text for LIKE
    if tags:
        for tag in tags:
            escaped = tag.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            q = q.filter(cast(Statement.topic_tags, String).like(f'%"{escaped}"%'))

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


@router.get("/statements/export")
def export_statements(
    fmt: str = Query("csv", pattern="^(csv|json)$"),
    search: Optional[str] = Query(None, max_length=200),
    speaker: Optional[list[str]] = Query(None),
    date_from: Optional[_dt.date] = Query(None),
    date_to: Optional[_dt.date] = Query(None),
    min_safety_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    max_safety_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    tags: Optional[list[str]] = Query(None),
    tagged_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    """Export filtered statements as CSV or JSON (max 5000 rows)."""
    q = db.query(Statement)
    if search:
        term = f"%{search}%"
        q = q.filter(or_(
            Statement.quote_en.ilike(term),
            Statement.speaker.ilike(term),
            Statement.venue_event.ilike(term),
        ))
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
    if tags:
        for tag in tags:
            escaped = tag.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            q = q.filter(Statement.topic_tags.like(f'%"{escaped}"%'))

    rows = q.order_by(Statement.date.desc().nullslast()).limit(5000).all()
    validated = [StatementOut.model_validate(r) for r in rows]

    if fmt == "json":
        payload = json.dumps(
            [v.model_dump(mode="json") for v in validated],
            indent=2, default=str,
        )
        return Response(
            content=payload,
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="statements.json"'},
        )

    buf = io.StringIO()
    fields = [
        "id", "date", "speaker", "role", "organization", "venue_event",
        "quote_en", "quote_zh", "ai_safety_score", "ai_safety_summary",
        "ai_safety_categories", "topic_tags", "source_url", "translation_source",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for v in validated:
        d = v.model_dump(mode="json")
        d["ai_safety_categories"] = "; ".join(d.get("ai_safety_categories") or [])
        d["topic_tags"] = "; ".join(d.get("topic_tags") or [])
        writer.writerow(d)

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="statements.csv"'},
    )


@router.get("/statements/{statement_id}", response_model=StatementOut)
def get_statement(statement_id: int, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    return StatementOut.model_validate(stmt)


@router.get("/speakers")
def list_speakers(db: Session = Depends(get_db)):
    rows = (
        db.query(Statement.speaker, func.count(Statement.id).label("n"))
        .group_by(Statement.speaker)
        .order_by(func.count(Statement.id).desc())
        .all()
    )
    return [{"speaker": r[0], "count": r[1]} for r in rows]


@router.get("/tags")
def list_tags(db: Session = Depends(get_db)):
    rows = db.query(Statement.topic_tags).all()
    tag_counts: dict[str, int] = {}
    for (tag_json,) in rows:
        if isinstance(tag_json, list):
            for t in tag_json:
                tag_counts[t] = tag_counts.get(t, 0) + 1
    return [{"tag": t, "count": c} for t, c in sorted(tag_counts.items(), key=lambda x: -x[1])]


@router.get("/stats", response_model=SiteStats)
def get_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(Statement.id)).scalar() or 0
    tagged = db.query(func.count(Statement.id)).filter(Statement.tagged_at.isnot(None)).scalar() or 0
    avg_score = db.query(func.avg(Statement.ai_safety_score)).scalar()

    top_speakers = (
        db.query(Statement.speaker, func.count(Statement.id).label("count"))
        .group_by(Statement.speaker)
        .order_by(func.count(Statement.id).desc())
        .limit(10)
        .all()
    )

    distribution = {}
    for label, lo, hi in [
        ("0.0–0.2", 0.0, 0.2),
        ("0.2–0.4", 0.2, 0.4),
        ("0.4–0.6", 0.4, 0.6),
        ("0.6–0.8", 0.6, 0.8),
        ("0.8–1.0", 0.8, 1.01),
    ]:
        count = (
            db.query(func.count(Statement.id))
            .filter(Statement.ai_safety_score >= lo, Statement.ai_safety_score < hi)
            .scalar()
        ) or 0
        distribution[label] = count

    week_ago = _dt.datetime.utcnow() - _dt.timedelta(days=7)
    recent = db.query(func.count(Statement.id)).filter(Statement.scraped_at >= week_ago).scalar() or 0

    return SiteStats(
        total_statements=total,
        tagged_statements=tagged,
        avg_safety_score=round(avg_score, 3) if avg_score else None,
        top_speakers=[{"speaker": s, "count": c} for s, c in top_speakers],
        safety_score_distribution=distribution,
        recent_7d=recent,
    )
