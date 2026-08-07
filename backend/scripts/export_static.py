#!/usr/bin/env python3
"""
Export all statements to static JSON/CSV for the GitHub Pages build.

Usage:
    python scripts/export_static.py [--db-path PATH] [--out-dir DIR]

Writes frontend/public/statements.json and frontend/public/statements.csv.
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("DB_PATH", "./data/db.sqlite")

DEFAULT_OUT = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "public")

CSV_FIELDS = [
    "id", "date", "speaker", "role", "organization", "venue_event",
    "quote_en", "quote_zh", "ai_safety_score", "ai_safety_summary",
    "ai_safety_categories", "topic_tags", "source_url", "translation_source",
]


def main():
    parser = argparse.ArgumentParser(description="Export statements to static JSON/CSV")
    parser.add_argument("--db-path", default="./data/db.sqlite")
    parser.add_argument("--out-dir", default=DEFAULT_OUT)
    args = parser.parse_args()

    os.environ["DB_PATH"] = args.db_path

    from app.database import SessionLocal, init_db
    from app.models import Statement
    from app.schemas import StatementOut

    init_db()
    db = SessionLocal()
    try:
        rows = db.query(Statement).order_by(Statement.date.desc().nullslast()).all()
        validated = [StatementOut.model_validate(r).model_dump(mode="json") for r in rows]
    finally:
        db.close()

    os.makedirs(args.out_dir, exist_ok=True)

    json_path = os.path.join(args.out_dir, "statements.json")
    with open(json_path, "w") as f:
        json.dump(validated, f, indent=2, ensure_ascii=False)

    csv_path = os.path.join(args.out_dir, "statements.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for d in validated:
            row = dict(d)
            row["ai_safety_categories"] = "; ".join(row.get("ai_safety_categories") or [])
            row["topic_tags"] = "; ".join(row.get("topic_tags") or [])
            writer.writerow(row)

    print(f"Exported {len(validated)} statements -> {json_path}, {csv_path}")


if __name__ == "__main__":
    main()
