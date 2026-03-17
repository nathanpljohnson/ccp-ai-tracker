#!/usr/bin/env python3
"""
Local script: Sync tagged statements from local SQLite to production.

Usage:
    python scripts/sync_db.py --target https://your-app.fly.dev --admin-key YOUR_KEY [--db-path PATH]

Exports all tagged statements and POSTs them to the production /api/admin/import endpoint.
"""
import argparse
import json
import logging
import os
import sys
from datetime import date, datetime

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def serialize(obj):
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    return obj


def main():
    parser = argparse.ArgumentParser(description="Sync tagged DB to production")
    parser.add_argument("--target", required=True, help="Production base URL, e.g. https://yourapp.fly.dev")
    parser.add_argument("--admin-key", required=True, help="Admin API key set on production")
    parser.add_argument("--db-path", default="./data/db.sqlite", help="Path to local SQLite DB")
    parser.add_argument("--untagged", action="store_true", help="Also sync untagged statements")
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()

    os.environ["DB_PATH"] = args.db_path
    os.environ.setdefault("ADMIN_API_KEY", args.admin_key)

    from app.database import SessionLocal, init_db
    from app.models import Statement

    init_db()
    db = SessionLocal()

    try:
        q = db.query(Statement)
        if not args.untagged:
            q = q.filter(Statement.tagged_at.isnot(None))
        statements = q.all()
        logger.info(f"Exporting {len(statements)} statements to {args.target}")

        # Serialize
        rows = []
        for s in statements:
            rows.append({
                col.name: serialize(getattr(s, col.name))
                for col in s.__table__.columns
            })

        # POST in batches
        client = httpx.Client(timeout=60)
        total_inserted = 0
        total_updated = 0

        for i in range(0, len(rows), args.batch_size):
            batch = rows[i:i + args.batch_size]
            resp = client.post(
                f"{args.target.rstrip('/')}/api/admin/import",
                json=batch,
                headers={"x-admin-key": args.admin_key},
            )
            resp.raise_for_status()
            result = resp.json()
            total_inserted += result.get("inserted", 0)
            total_updated += result.get("updated", 0)
            logger.info(f"Batch {i//args.batch_size + 1}: inserted={result.get('inserted')} updated={result.get('updated')}")

        logger.info(f"Sync complete. Total inserted={total_inserted} updated={total_updated}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
