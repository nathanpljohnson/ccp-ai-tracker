"""Base scraper class."""
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; CCPAITracker/1.0; "
        "+https://github.com/your-org/ccp-ai-tracker)"
    )
}

AI_KEYWORDS_EN = [
    "artificial intelligence", "AI", "machine learning", "deep learning",
    "large language model", "LLM", "generative AI", "AI governance",
    "AI safety", "AI regulation", "AI development", "AI strategy",
    "intelligent", "algorithm", "neural network", "automation",
]

AI_KEYWORDS_ZH = [
    "人工智能", "AI", "机器学习", "深度学习", "大模型", "大语言模型",
    "生成式AI", "智能", "算法", "自动化", "人工智能安全", "人工智能治理",
]


@dataclass
class RawStatement:
    speaker: str
    quote_en: str
    source_url: str
    role: Optional[str] = None
    organization: Optional[str] = None
    date: Optional[date] = None
    venue_event: Optional[str] = None
    quote_zh: Optional[str] = None
    translation_source: Optional[str] = None
    topic_tags: list[str] = field(default_factory=list)
    linked_policy_docs: list[dict] = field(default_factory=list)


class BaseScraper(ABC):
    name: str = "base"
    source_label: str = "Unknown"

    def __init__(self):
        self.client = httpx.Client(
            headers=HEADERS,
            timeout=30,
            follow_redirects=True,
        )

    def close(self):
        self.client.close()

    def get(self, url: str, **kwargs) -> httpx.Response:
        try:
            resp = self.client.get(url, **kwargs)
            resp.raise_for_status()
            return resp
        except httpx.HTTPError as e:
            logger.warning(f"[{self.name}] HTTP error fetching {url}: {e}")
            raise

    @abstractmethod
    def scrape(self) -> list[RawStatement]:
        """Return a list of RawStatement objects."""
        ...

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
