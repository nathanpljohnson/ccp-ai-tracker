#!/usr/bin/env python3
"""
Local script: Run Ollama tagging on all untagged statements.

Usage:
    python scripts/tag_untagged.py [--db-path PATH] [--model MODEL] [--limit N]

Requires Ollama running locally: https://ollama.com
Recommended models: llama3.2, mistral, phi3
"""
import argparse
import logging
import os
import sys
from datetime import datetime

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("DB_PATH", "./data/db.sqlite")

from app.database import SessionLocal, init_db
from app.models import Statement
from app.tagger import OllamaTagger

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Tag untagged statements with Ollama")
    parser.add_argument("--db-path", default="./data/db.sqlite")
    parser.add_argument("--model", default=None, help="Ollama model name")
    parser.add_argument("--limit", type=int, default=0, help="Max statements to tag (0=all)")
    parser.add_argument("--retag", action="store_true", help="Re-tag already tagged statements")
    args = parser.parse_args()

    os.environ["DB_PATH"] = args.db_path
    if args.model:
        os.environ["OLLAMA_MODEL"] = args.model

    init_db()
    db = SessionLocal()

    try:
        q = db.query(Statement)
        if not args.retag:
            q = q.filter(Statement.tagged_at.is_(None))
        if args.limit > 0:
            q = q.limit(args.limit)
        statements = q.all()

        logger.info(f"Found {len(statements)} statements to tag")
        if not statements:
            return

        tagged = 0
        failed = 0

        with OllamaTagger() as tagger:
            for i, stmt in enumerate(statements, 1):
                logger.info(f"[{i}/{len(statements)}] Tagging: {stmt.speaker} — {stmt.source_url[:60]}")
                result = tagger.tag(
                    speaker=stmt.speaker,
                    role=stmt.role or "",
                    date_str=str(stmt.date) if stmt.date else "",
                    quote=stmt.quote_en,
                )
                if result:
                    stmt.ai_safety_score = result.ai_safety_score
                    stmt.ai_safety_summary = result.ai_safety_summary
                    stmt.ai_safety_categories = result.ai_safety_categories
                    # Merge topic tags
                    existing_tags = set(stmt.topic_tags or [])
                    stmt.topic_tags = list(existing_tags | set(result.topic_tags))
                    stmt.tagged_at = datetime.utcnow()
                    db.commit()
                    tagged += 1
                    logger.info(f"  -> score={result.ai_safety_score:.2f} categories={result.ai_safety_categories}")
                else:
                    failed += 1
                    logger.warning(f"  -> tagging failed, skipping")

        logger.info(f"Done. Tagged: {tagged}, Failed: {failed}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
