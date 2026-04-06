import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

URLS = [
    "https://www.gulftalent.com/jobs/it-software",
    "https://www.gulftalent.com/jobs/mobile-development",
]
KEYWORDS = {"flutter", "react native", "mobile", "android", "ios", "dart"}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


class GulfTalentFetcher(BaseFetcher):
    platform = "gulftalent"

    def fetch(self) -> list:
        posts = []
        seen_urls: set = set()
        for url in URLS:
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")
                cards = soup.select(".job-listing, .job_listing, article.job, li.job")
                for card in cards:
                    title_el = card.select_one("h2 a, h3 a, .job-title a, .title a")
                    company_el = card.select_one(".company, .employer, .company-name")
                    location_el = card.select_one(".location, .city, .region")
                    link_el = card.select_one("a[href*='job'], a[href*='vacancy']")

                    title = title_el.get_text(strip=True) if title_el else ""
                    company = company_el.get_text(strip=True) if company_el else None
                    location = location_el.get_text(strip=True) if location_el else None
                    href = link_el["href"] if link_el else None
                    if href and href.startswith("/"):
                        href = f"https://www.gulftalent.com{href}"
                    if href in seen_urls:
                        continue
                    seen_urls.add(href or title)

                    if not title:
                        continue
                    if not any(k in title.lower() for k in KEYWORDS):
                        continue

                    raw = f"{title}\n{company or ''}\n{location or ''}\nFull-time | Gulf"
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "company_name": company,
                        "location": location,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "region": "MENA",
                        "pre_mode_hint": "C",
                    })
                time.sleep(2)
            except Exception as e:
                logger.error(f"[gulftalent] failed for {url}: {e}")
        return posts
