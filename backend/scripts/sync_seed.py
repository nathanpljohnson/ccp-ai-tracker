#!/usr/bin/env python3
"""
Push all locally tagged statements to a freshly deployed Fly.io instance.
Run this once after first deploy:

    python scripts/sync_seed.py \
        --target https://ccp-ai-tracker.fly.dev \
        --admin-key YOUR_KEY
"""
import argparse, json, logging, os, sys
from datetime import date, datetime

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)


def serial(v):
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True)
    p.add_argument("--admin-key", required=True)
    p.add_argument("--db-path", default="./data/db.sqlite")
    args = p.parse_args()

    os.environ["DB_PATH"] = args.db_path
    from app.database import SessionLocal, init_db
    from app.models import Statement

    init_db()
    db = SessionLocal()
    statements = db.query(Statement).all()
    logger.info(f"Exporting {len(statements)} statements → {args.target}")

    rows = []
    for s in statements:
        rows.append({c.name: serial(getattr(s, c.name)) for c in s.__table__.columns})

    client = httpx.Client(timeout=60)
    BATCH = 50
    total_inserted = total_updated = 0
    for i in range(0, len(rows), BATCH):
        batch = rows[i:i+BATCH]
        r = client.post(
            f"{args.target.rstrip('/')}/api/admin/import",
            json=batch,
            headers={"x-admin-key": args.admin_key},
        )
        r.raise_for_status()
        res = r.json()
        total_inserted += res.get("inserted", 0)
        total_updated += res.get("updated", 0)
        logger.info(f"  batch {i//BATCH+1}: +{res.get('inserted')} updated={res.get('updated')}")

    logger.info(f"Done. inserted={total_inserted} updated={total_updated}")
    db.close()


if __name__ == "__main__":
    main()
