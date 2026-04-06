import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

URLS = [
    "https://www.bayt.com/en/international/jobs/mobile-developer-jobs/",
    "https://www.bayt.com/en/international/jobs/flutter-developer-jobs/",
    "https://www.bayt.com/en/international/jobs/react-native-developer-jobs/",
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


class BaytFetcher(BaseFetcher):
    platform = "bayt"

    def fetch(self) -> list:
        posts = []
        seen_urls: set = set()
        for url in URLS:
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")
                cards = soup.select("li[data-js-job], .has-pointer-d, article.job")
                for card in cards:
                    title_el = card.select_one("h2 a, .jb-title a, [itemprop='title']")
                    company_el = card.select_one(".jb-comp-name, [itemprop='hiringOrganization']")
                    location_el = card.select_one(".jb-loc, [itemprop='jobLocation']")
                    salary_el = card.select_one(".jb-salary, .salary")
                    link_el = card.select_one("h2 a, a[href*='/job/']")

                    title = title_el.get_text(strip=True) if title_el else ""
                    company = company_el.get_text(strip=True) if company_el else None
                    location = location_el.get_text(strip=True) if location_el else None
                    salary = salary_el.get_text(strip=True) if salary_el else None
                    href = link_el["href"] if link_el else None
                    if href and href.startswith("/"):
                        href = f"https://www.bayt.com{href}"
                    if href in seen_urls:
                        continue
                    seen_urls.add(href or title)

                    if not title:
                        continue

                    raw = f"{title}\n{company or ''}\n{location or ''}\n{salary or ''}\nFull-time | MENA"
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "company_name": company,
                        "location": location,
                        "salary_raw_text": salary,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "region": "MENA",
                        "pre_mode_hint": "C",
                    })
                time.sleep(2)
            except Exception as e:
                logger.error(f"[bayt] failed for {url}: {e}")
        return posts
