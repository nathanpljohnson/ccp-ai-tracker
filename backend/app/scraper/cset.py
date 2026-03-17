"""Scraper for CSET (Georgetown) — AI-focused translations and analysis.

Uses a browser-like user agent since CSET blocks default scrapers.
Article URLs: https://cset.georgetown.edu/publication/[slug]/
Listing: https://cset.georgetown.edu/publications/?type=translation
"""
import logging
import re
from datetime import date

from bs4 import BeautifulSoup

from app.scraper.base import AI_KEYWORDS_EN, BaseScraper, RawStatement
from app.scraper.xinhua import _extract_speaker, _parse_date

logger = logging.getLogger(__name__)

BASE_URL = "https://cset.georgetown.edu"
LISTING_URLS = [
    f"{BASE_URL}/publications/?type=translation&topic=ai-policy",
    f"{BASE_URL}/publications/?type=translation",
    f"{BASE_URL}/publications/?topic=ai-policy",
]

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


class CsetScraper(BaseScraper):
    name = "cset"
    source_label = "CSET Georgetown"

    def scrape(self) -> list[RawStatement]:
        results = []
        for listing_url in LISTING_URLS:
            try:
                results.extend(self._scrape_listing(listing_url))
            except Exception as e:
                logger.warning(f"[{self.name}] Error scraping {listing_url}: {e}")
            if results:
                break  # Stop after first successful listing
        seen = set()
        return [r for r in results if not (r.source_url in seen or seen.add(r.source_url))]

    def _scrape_listing(self, listing_url: str) -> list[RawStatement]:
        try:
            resp = self.client.get(listing_url, headers=BROWSER_HEADERS)
            resp.raise_for_status()
        except Exception:
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            link_text = a.get_text(strip=True)
            if "/publication/" in href:
                full_url = href if href.startswith("http") else BASE_URL + href
                if any(kw.lower() in link_text.lower() for kw in AI_KEYWORDS_EN + ["China", "PLA", "technology"]):
                    links.append((full_url, link_text))

        statements = []
        for url, title in links[:25]:
            try:
                stmt = self._fetch_publication(url, title)
                if stmt:
                    statements.append(stmt)
            except Exception as e:
                logger.debug(f"[{self.name}] Failed {url}: {e}")
        return statements

    def _fetch_publication(self, url: str, title: str = "") -> RawStatement | None:
        try:
            resp = self.client.get(url, headers=BROWSER_HEADERS)
            resp.raise_for_status()
        except Exception:
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        body = (
            soup.find("div", class_="entry-content")
            or soup.find("div", class_="content")
            or soup.find("main")
        )
        if not body:
            return None

        text = " ".join(p.get_text(strip=True) for p in body.find_all("p"))
        if len(text) < 100:
            return None

        if not any(kw.lower() in text.lower() for kw in AI_KEYWORDS_EN):
            return None

        speaker, role = _extract_speaker(text)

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
            translation_source="CSET Georgetown",
            topic_tags=[kw for kw in AI_KEYWORDS_EN if kw.lower() in text.lower()][:5],
        )
