"""Scraper for gov.cn (Chinese government portal) — policy documents.

Search endpoint: http://sousuo.www.gov.cn/sousuo/search.shtml
"""
import logging
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from app.scraper.base import AI_KEYWORDS_EN, AI_KEYWORDS_ZH, BaseScraper, RawStatement
from app.scraper.xinhua import _extract_speaker, _parse_date

logger = logging.getLogger(__name__)

SEARCH_URL = "http://sousuo.www.gov.cn/sousuo/search.shtml"
BASE = "https://www.gov.cn"


class GovCnScraper(BaseScraper):
    name = "gov_cn"
    source_label = "Chinese Government (gov.cn)"

    def scrape(self) -> list[RawStatement]:
        results = []
        for keyword in ["人工智能", "AI", "大模型", "人工智能安全"]:
            try:
                results.extend(self._search(keyword))
            except Exception as e:
                logger.warning(f"[{self.name}] Error with '{keyword}': {e}")
        seen = set()
        return [r for r in results if not (r.source_url in seen or seen.add(r.source_url))]

    def _search(self, keyword: str) -> list[RawStatement]:
        params = {
            "code": "17da70961a7",
            "dataTypeId": "107",
            "searchWord": keyword,
        }
        try:
            resp = self.get(SEARCH_URL, params=params)
        except Exception:
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        items = (
            soup.select("ul.res-list li")
            or soup.select("div.result_box li")
            or soup.select("div.search-results li")
        )
        statements = []

        for item in items[:10]:
            link = item.find("a", href=True)
            if not link:
                continue
            url = link["href"]
            if not url.startswith("http"):
                url = BASE + url
            try:
                stmt = self._fetch_doc(url)
                if stmt:
                    statements.append(stmt)
            except Exception as e:
                logger.debug(f"[{self.name}] Failed {url}: {e}")

        return statements

    def _fetch_doc(self, url: str) -> RawStatement | None:
        resp = self.get(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        body = (
            soup.find("div", class_="article")
            or soup.find("div", id="UCAP-CONTENT")
            or soup.find("div", class_="con")
            or soup.find("article")
        )
        if not body:
            return None

        text_zh = " ".join(p.get_text(strip=True) for p in body.find_all("p"))
        if len(text_zh) < 50:
            return None

        if not any(kw in text_zh for kw in AI_KEYWORDS_ZH):
            return None

        title_tag = soup.find("h1") or soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        speaker = "State Council"
        if "中共中央" in title or "中央" in text_zh[:200]:
            speaker = "CCP Central Committee"
        elif "国务院" in title:
            speaker = "State Council"
        elif "工信部" in title or "工业和信息化" in title:
            speaker = "Ministry of Industry and Information Technology (MIIT)"
        role = "Policy Document"

        date_tag = soup.find("span", class_="date") or soup.find("p", class_="page_date")
        article_date = _parse_date(date_tag.get_text()) if date_tag else None

        quote_zh = text_zh[:1000]
        quote_en = f"[Chinese policy document — requires translation] {title}"

        return RawStatement(
            speaker=speaker,
            role=role,
            organization="State Council / CCP",
            date=article_date,
            venue_event=title,
            quote_en=quote_en,
            quote_zh=quote_zh,
            source_url=url,
            translation_source=None,
            topic_tags=[kw for kw in AI_KEYWORDS_ZH if kw in text_zh][:5],
        )
