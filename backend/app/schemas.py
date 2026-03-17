import datetime as _dt
from typing import Union

from pydantic import BaseModel, ConfigDict


class StatementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    speaker: str
    role: Union[str, None] = None
    organization: Union[str, None] = None
    date: Union[_dt.date, None] = None
    venue_event: Union[str, None] = None
    quote_en: str
    quote_zh: Union[str, None] = None
    translation_source: Union[str, None] = None
    source_url: str
    topic_tags: list[str] = []
    ai_safety_score: Union[float, None] = None
    ai_safety_summary: Union[str, None] = None
    ai_safety_categories: list[str] = []
    linked_policy_docs: list[dict] = []
    scraped_at: _dt.datetime
    tagged_at: Union[_dt.datetime, None] = None
    created_at: _dt.datetime
    updated_at: _dt.datetime


class StatementsPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[StatementOut]


class SiteStats(BaseModel):
    total_statements: int
    tagged_statements: int
    avg_safety_score: Union[float, None] = None
    top_speakers: list[dict]
    safety_score_distribution: dict[str, int]


# Keep these for the admin import endpoint
class StatementCreate(BaseModel):
    speaker: str
    role: Union[str, None] = None
    organization: Union[str, None] = None
    date: Union[_dt.date, None] = None
    venue_event: Union[str, None] = None
    quote_en: str
    quote_zh: Union[str, None] = None
    translation_source: Union[str, None] = None
    source_url: str
    topic_tags: list[str] = []
    ai_safety_score: Union[float, None] = None
    ai_safety_summary: Union[str, None] = None
    ai_safety_categories: list[str] = []
    linked_policy_docs: list[dict] = []
