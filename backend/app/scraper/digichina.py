"""Scraper for DigiChina (Stanford CISAC) — curated CCP AI translations.

Article URLs: https://digichina.stanford.edu/work/[slug]/
Listing page: https://digichina.stanford.edu/work/type/translation/
"""
import logging
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from app.scraper.base import AI_KEYWORDS_EN, BaseScraper, RawStatement
from app.scraper.xinhua import _extract_speaker, _parse_date

logger = logging.getLogger(__name__)

BASE_URL = "https://digichina.stanford.edu"
LISTING_PAGES = [
    f"{BASE_URL}/work/type/translation/",
]

AI_KEYWORDS_BROAD = AI_KEYWORDS_EN + ["algorithm", "digital", "technology", "data", "cyber", "autonomous"]


class DigiChinaScraper(BaseScraper):
    name = "digichina"
    source_label = "DigiChina (Stanford CISAC)"

    def scrape(self) -> list[RawStatement]:
        results = []
        for url in LISTING_PAGES:
            try:
                results.extend(self._scrape_listing(url))
            except Exception as e:
                logger.warning(f"[{self.name}] Error scraping {url}: {e}")
        seen = set()
        return [r for r in results if not (r.source_url in seen or seen.add(r.source_url))]

    def _scrape_listing(self, listing_url: str) -> list[RawStatement]:
        try:
            resp = self.get(listing_url)
        except Exception:
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            link_text = a.get_text(strip=True)
            if "/work/" in href and href != listing_url:
                full_url = href if href.startswith("http") else BASE_URL + href
                if any(kw.lower() in link_text.lower() for kw in AI_KEYWORDS_BROAD):
                    links.append((full_url, link_text))

        statements = []
        for url, title in links[:25]:
            try:
                stmt = self._fetch_article(url, title)
                if stmt:
                    statements.append(stmt)
            except Exception as e:
                logger.debug(f"[{self.name}] Failed {url}: {e}")
        return statements

    def _fetch_article(self, url: str, title: str = "") -> RawStatement | None:
        resp = self.get(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        body = (
            soup.find("div", class_="entry-content")
            or soup.find("div", class_="post-content")
            or soup.find("div", class_="content-area")
            or soup.find("article")
        )
        if not body:
            return None

        text = " ".join(p.get_text(strip=True) for p in body.find_all("p"))
        if len(text) < 100:
            return None

        if not any(kw.lower() in text.lower() for kw in AI_KEYWORDS_EN):
            return None

        speaker, role = _extract_speaker(text)
        if speaker == "CCP Official":
            meta = soup.find("div", class_="document-meta") or soup.find("p", class_="intro")
            if meta:
                m = re.search(r"Issued by[:\s]+([^\n,]+)", meta.get_text())
                if m:
                    speaker = m.group(1).strip()

        date_tag = soup.find("time") or soup.find("span", class_="date")
        article_date = None
        if date_tag:
            dt_str = date_tag.get("datetime", "") or date_tag.get_text(strip=True)
            article_date = _parse_date(dt_str)

        if not title:
            title_tag = soup.find("h1")
            title = title_tag.get_text(strip=True) if title_tag else ""

        quote = text[:1000]
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if any(kw.lower() in sent.lower() for kw in AI_KEYWORDS_EN):
                quote = sent
                break

        return RawStatement(
            speaker=speaker,
            role=role,
            organization="CCP / Chinese Government",
            date=article_date,
            venue_event=title,
            quote_en=quote,
            source_url=url,
            translation_source="DigiChina (Stanford CISAC)",
            topic_tags=[kw for kw in AI_KEYWORDS_EN if kw.lower() in text.lower()][:5],
        )
