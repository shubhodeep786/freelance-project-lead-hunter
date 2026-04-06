import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

SEARCH_URLS = [
    "https://otta.com/jobs/search?query=flutter+developer",
    "https://otta.com/jobs/search?query=react+native+developer",
    "https://otta.com/jobs/search?query=mobile+engineer",
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


class OttaFetcher(BaseFetcher):
    platform = "otta"

    def fetch(self) -> list:
        posts = []
        seen_urls: set = set()
        for url in SEARCH_URLS:
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")

                # Otta is React-heavy — grab what static content is available
                cards = soup.select("article, [class*='JobCard'], [class*='job-card'], li[class*='job']")
                for card in cards:
                    title_el = card.select_one("h2, h3, [class*='title']")
                    company_el = card.select_one("[class*='company'], [class*='employer']")
                    location_el = card.select_one("[class*='location']")
                    salary_el = card.select_one("[class*='salary'], [class*='compensation']")
                    link_el = card.select_one("a[href]")

                    title = title_el.get_text(strip=True) if title_el else ""
                    company = company_el.get_text(strip=True) if company_el else None
                    location = location_el.get_text(strip=True) if location_el else None
                    salary = salary_el.get_text(strip=True) if salary_el else None
                    href = link_el["href"] if link_el else None
                    if href and href.startswith("/"):
                        href = f"https://otta.com{href}"
                    if href in seen_urls:
                        continue
                    seen_urls.add(href or title)

                    if not title:
                        continue

                    raw = f"{title}\n{company or ''}\n{location or ''}\n{salary or ''}\nFull-time"
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "company_name": company,
                        "location": location,
                        "salary_raw_text": salary,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "pre_mode_hint": "C",
                    })
                time.sleep(2)
            except Exception as e:
                logger.error(f"[otta] failed for {url}: {e}")
        return posts
