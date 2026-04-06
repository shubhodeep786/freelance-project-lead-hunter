import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

BASE_URLS = [
    "https://www.freelancer.com/jobs/mobile-development/",
    "https://www.freelancer.com/jobs/android/",
    "https://www.freelancer.com/jobs/iphone-ipad/",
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


class FreelancerFetcher(BaseFetcher):
    platform = "freelancer"

    def fetch(self) -> list:
        posts = []
        seen_urls: set = set()
        for base_url in BASE_URLS:
            try:
                r = requests.get(base_url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")

                job_rows = soup.select(".JobSearchCard-item, .job-card, [data-job-id]")
                for row in job_rows:
                    title_el = row.select_one(".JobSearchCard-primary-heading a, h2 a, .job-title")
                    budget_el = row.select_one(".JobSearchCard-primary-price, .budget")
                    desc_el = row.select_one(".JobSearchCard-primary-description, .description")
                    tags_el = row.select(".JobSearchCard-primary-tagsLink, .skill-tag")

                    title = title_el.get_text(strip=True) if title_el else ""
                    budget = budget_el.get_text(strip=True) if budget_el else None
                    desc = desc_el.get_text(strip=True)[:200] if desc_el else ""
                    tags = " ".join(t.get_text(strip=True) for t in tags_el)

                    href = title_el["href"] if title_el and title_el.get("href") else None
                    if href:
                        if href.startswith("/"):
                            href = f"https://www.freelancer.com{href}"
                        if href in seen_urls:
                            continue
                        seen_urls.add(href)

                    combined = f"{title} {tags}".lower()
                    if not any(k in combined for k in KEYWORDS):
                        continue

                    raw = f"{title}\n{desc}\nBudget: {budget or 'Not stated'}\nTags: {tags}"
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "rate_raw_text": budget,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "pre_mode_hint": "B",
                    })
                time.sleep(2)
            except Exception as e:
                logger.error(f"[freelancer] failed for {base_url}: {e}")
        return posts
