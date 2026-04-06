import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

SEARCH_URLS = [
    "https://www.dice.com/jobs?q=flutter+developer&radius=30&radiusUnit=mi&page=1&pageSize=20&filters.employmentType=FULLTIME&language=en",
    "https://www.dice.com/jobs?q=react+native+developer&radius=30&radiusUnit=mi&page=1&pageSize=20&filters.employmentType=FULLTIME&language=en",
    "https://www.dice.com/jobs?q=mobile+developer&radius=30&radiusUnit=mi&page=1&pageSize=20&filters.employmentType=FULLTIME&language=en&filters.postedDate=ONE",
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


class DiceFetcher(BaseFetcher):
    platform = "dice"

    def fetch(self) -> list:
        posts = []
        seen_ids: set = set()
        for url in SEARCH_URLS:
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")

                cards = soup.select("dhi-search-card, .card, [data-cy='card']")
                if not cards:
                    # Fallback: Dice uses web components — try JSON in script tags
                    import json, re
                    scripts = soup.select("script[type='application/json']")
                    for script in scripts:
                        try:
                            data = json.loads(script.string or "")
                            jobs = data.get("props", {}).get("pageProps", {}).get("initialState", {}).get("jobs", {}).get("hits", [])
                            for job in jobs:
                                job_id = job.get("id", "")
                                if job_id in seen_ids:
                                    continue
                                seen_ids.add(job_id)
                                title = job.get("title", "")
                                company = job.get("hiringOrganization", {}).get("name") if isinstance(job.get("hiringOrganization"), dict) else job.get("company", "")
                                location = job.get("jobLocation", [{}])[0].get("displayName", "") if job.get("jobLocation") else ""
                                raw = f"{title}\n{company}\n{location}\nFull-time"
                                posts.append({
                                    "raw_text": raw,
                                    "post_url": f"https://www.dice.com/job-detail/{job_id}",
                                    "job_title": title,
                                    "company_name": company,
                                    "location": location,
                                    "platform": self.platform,
                                    "fetched_at": datetime.utcnow(),
                                    "pre_mode_hint": "C",
                                })
                        except Exception:
                            pass

                for card in cards:
                    title_el = card.select_one("h5, h2, .job-title, [data-cy='card-title']")
                    company_el = card.select_one(".company-name, [data-cy='card-company']")
                    location_el = card.select_one(".location, [data-cy='card-location']")
                    link_el = card.select_one("a[href*='job-detail']")

                    title = title_el.get_text(strip=True) if title_el else ""
                    company = company_el.get_text(strip=True) if company_el else None
                    location = location_el.get_text(strip=True) if location_el else None
                    href = link_el["href"] if link_el else None
                    if href and href.startswith("/"):
                        href = f"https://www.dice.com{href}"

                    uid = href or title
                    if uid in seen_ids:
                        continue
                    seen_ids.add(uid)

                    if not title:
                        continue

                    raw = f"{title}\n{company or ''}\n{location or ''}\nFull-time"
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "company_name": company,
                        "location": location,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "pre_mode_hint": "C",
                    })
                time.sleep(2)
            except Exception as e:
                logger.error(f"[dice] failed for {url}: {e}")
        return posts
