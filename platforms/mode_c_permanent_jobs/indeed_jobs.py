import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

try:
    from fake_useragent import UserAgent
    _UA = UserAgent()
    def _get_ua():
        return _UA.random
except Exception:
    def _get_ua():
        return "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

SEARCH_TERMS = [
    "flutter developer",
    "react native developer",
    "mobile developer",
    "senior mobile engineer",
    "android ios developer",
]
BASE_URL = (
    "https://www.indeed.com/jobs?q={query}"
    "&jt=fulltime"
    "&remotejob=032b3046-06a3-4876-8dfd-474eb5e7ed11"
    "&sort=date"
)


class IndeedFetcher(BaseFetcher):
    platform = "indeed"

    def fetch(self) -> list:
        posts = []
        for term in SEARCH_TERMS:
            try:
                url = BASE_URL.format(query=term.replace(" ", "+"))
                headers = {
                    "User-Agent": _get_ua(),
                    "Accept-Language": "en-US,en;q=0.9",
                }
                r = requests.get(url, headers=headers, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")
                job_cards = soup.select(".job_seen_beacon")
                for card in job_cards:
                    title_el = card.select_one("h2.jobTitle span")
                    company_el = card.select_one("[data-testid='company-name']")
                    location_el = card.select_one("[data-testid='text-location']")
                    salary_el = card.select_one(".metadata.salary-snippet-container")
                    link_el = card.select_one("h2.jobTitle a")

                    title = title_el.get_text(strip=True) if title_el else "Unknown"
                    company = company_el.get_text(strip=True) if company_el else None
                    location = location_el.get_text(strip=True) if location_el else None
                    salary = salary_el.get_text(strip=True) if salary_el else None
                    job_id = link_el.get("data-jk") if link_el else None
                    post_url = f"https://www.indeed.com/viewjob?jk={job_id}" if job_id else None

                    raw = f"{title}\n{company or ''}\n{location or ''}\n{salary or ''}\nFull-time"
                    posts.append({
                        "raw_text": raw,
                        "post_url": post_url,
                        "job_title": title,
                        "company_name": company,
                        "location": location,
                        "salary_raw_text": salary,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "is_remote": "remote" in (location or "").lower(),
                        "pre_mode_hint": "C",
                    })
                time.sleep(3)
            except Exception as e:
                logger.error(f"[indeed] failed for '{term}': {e}")
        return posts
