import json
from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, Float, Integer, String, Text, func
from sqlalchemy.types import TypeDecorator

from app.database import Base


class JSONEncodedList(TypeDecorator):
    """Stores a Python list as a JSON string in SQLite."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return "[]"
        return json.dumps(value)

    def process_result_value(self, value, dialect):
        if not value:
            return []
        return json.loads(value)


class Statement(Base):
    __tablename__ = "statements"

    id = Column(Integer, primary_key=True, index=True)
    speaker = Column(String(200), nullable=False, index=True)
    role = Column(String(300), nullable=True)
    organization = Column(String(300), nullable=True)
    date = Column(Date, nullable=True, index=True)
    venue_event = Column(String(500), nullable=True)
    quote_en = Column(Text, nullable=False)
    quote_zh = Column(Text, nullable=True)
    translation_source = Column(String(300), nullable=True)
    source_url = Column(String(2000), nullable=False, unique=True, index=True)
    topic_tags = Column(JSONEncodedList, nullable=False, default=list)
    ai_safety_score = Column(Float, nullable=True, index=True)
    ai_safety_summary = Column(Text, nullable=True)
    ai_safety_categories = Column(JSONEncodedList, nullable=False, default=list)
    linked_policy_docs = Column(JSONEncodedList, nullable=False, default=list)
    scraped_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    tagged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
