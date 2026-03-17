"""Scraper for Xinhua News English edition.

Xinhua doesn't have a public search API — we scrape their section listing pages
(china/, scitech/, world/) and filter for AI-related articles.
"""
import logging
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from app.scraper.base import AI_KEYWORDS_EN, BaseScraper, RawStatement

logger = logging.getLogger(__name__)

BASE = "https://english.news.cn"

# List pages contain ../YYYYMMDD/hash/c.html relative links
SECTION_URLS = [
    f"{BASE}/list/china-science.htm",
    f"{BASE}/list/china-business.htm",
    f"{BASE}/list/latestnews.htm",
]

# Stricter keywords — must match as a meaningful phrase, not just "AI"
STRONG_AI_KEYWORDS = [
    "artificial intelligence", "machine learning", "large language model",
    "generative AI", "AI governance", "AI development", "AI safety",
    "AI regulation", "AI policy", "deep learning", "neural network",
    "人工智能",
]

KNOWN_LEADERS = {
    "Xi Jinping": "General Secretary, President",
    "Li Qiang": "Premier, State Council",
    "Li Keqiang": "Former Premier",
    "Wang Yi": "Foreign Minister",
    "Zhao Leji": "Chairman, National People's Congress",
    "Wang Huning": "Standing Committee, CPPCC",
    "Cai Qi": "Central Secretariat",
    "Ding Xuexiang": "Executive Vice Premier",
}


def _extract_speaker(text: str) -> tuple[str, str | None]:
    for name, role in KNOWN_LEADERS.items():
        if name.lower() in text.lower():
            return name, role
    m = re.search(r"(?:said|stated|noted|stressed|emphasized)\s+([A-Z][a-z]+\s+[A-Z][a-z]+)", text)
    if m:
        return m.group(1), None
    return "CCP Official", None


def _parse_date(text: str) -> date | None:
    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%d %B %Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    m = re.search(r"(\d{4})(\d{2})(\d{2})", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


class XinhuaScraper(BaseScraper):
    name = "xinhua"
    source_label = "Xinhua News"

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

        # Resolve relative URLs against list page base
        from urllib.parse import urljoin
        links = []
        seen_urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            link_text = a.get_text(strip=True)
            if "/c.html" in href or "/c_" in href:
                full_url = urljoin(section_url, href)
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

        body_div = (
            soup.find("div", class_="article")
            or soup.find("div", id="detailContent")
            or soup.find("div", class_="content")
            or soup.find("article")
        )
        if not body_div:
            return None

        text = " ".join(p.get_text(strip=True) for p in body_div.find_all("p"))
        if not text or len(text) < 100:
            return None

        if not any(kw.lower() in text.lower() for kw in AI_KEYWORDS_EN):
            return None

        speaker, role = _extract_speaker(text)

        article_date = _parse_date(url)
        if not article_date:
            date_tag = soup.find("span", class_="date") or soup.find("p", class_="time")
            if date_tag:
                article_date = _parse_date(date_tag.get_text(strip=True))

        if not title:
            title_tag = soup.find("h1") or soup.find("title")
            title = title_tag.get_text(strip=True) if title_tag else ""

        quote = text[:1000]
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if any(kw.lower() in sent.lower() for kw in AI_KEYWORDS_EN):
                quote = sent
                break

        tags = [kw for kw in AI_KEYWORDS_EN if kw.lower() in text.lower()][:5]

        return RawStatement(
            speaker=speaker,
            role=role,
            organization="Xinhua / Chinese Government",
            date=article_date,
            venue_event=title,
            quote_en=quote,
            source_url=url,
            translation_source="Xinhua News (Official English)",
            topic_tags=tags,
        )
