"""Scraper for Global Times.

Article URLs follow: https://www.globaltimes.cn/page/YYYYMM/NNNNNN.shtml
Section pages: /china/index.html, /opinion/index.html, /tech/index.html
"""
import logging
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from app.scraper.base import AI_KEYWORDS_EN, BaseScraper, RawStatement
from app.scraper.xinhua import _extract_speaker, _parse_date

logger = logging.getLogger(__name__)

BASE = "https://www.globaltimes.cn"

SECTION_URLS = [
    f"{BASE}/china/index.html",
    f"{BASE}/opinion/index.html",
    f"{BASE}/Editors_Pick/index.html",
]


class GlobalTimesScraper(BaseScraper):
    name = "global_times"
    source_label = "Global Times"

    def scrape(self) -> list[RawStatement]:
        results = []
        for section_url in SECTION_URLS:
            try:
                results.extend(self._scrape_section(section_url))
            except Exception as e:
                logger.warning(f"[{self.name}] Error scraping {section_url}: {e}")
        seen = set()
        return [r for r in results if not (r.source_url in seen or seen.add(r.source_url))]

    def _scrape_section(self, section_url: str) -> list[RawStatement]:
        resp = self.get(section_url)
        soup = BeautifulSoup(resp.text, "html.parser")

        # Collect all article links — filter by body content, not title
        links = []
        seen_urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            link_text = a.get_text(strip=True)
            if "/page/" in href and ".shtml" in href and len(link_text) > 10:
                full_url = href if href.startswith("http") else BASE + href
                if full_url not in seen_urls:
                    seen_urls.add(full_url)
                    links.append((full_url, link_text))

        statements = []
        for url, title in links[:15]:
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
            soup.find("div", class_="article_right")
            or soup.find("div", itemprop="articleBody")
            or soup.find("div", class_="text_con")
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

        # Date from URL: /page/YYYYMM/
        article_date = None
        m = re.search(r"/page/(\d{6})/", url)
        if m:
            try:
                article_date = datetime.strptime(m.group(1) + "01", "%Y%m%d").date()
            except ValueError:
                pass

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
            organization="Global Times / CCP Media",
            date=article_date,
            venue_event=title,
            quote_en=quote,
            source_url=url,
            translation_source="Global Times (English)",
            topic_tags=[kw for kw in AI_KEYWORDS_EN if kw.lower() in text.lower()][:5],
        )
