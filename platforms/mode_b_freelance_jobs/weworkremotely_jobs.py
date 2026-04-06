import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

BASE_URL = "https://weworkremotely.com/categories/remote-programming-jobs"
KEYWORDS = {"flutter", "react native", "mobile", "android", "ios", "dart"}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


class WeWorkRemotelyFetcher(BaseFetcher):
    platform = "weworkremotely"

    def fetch(self) -> list:
        posts = []
        try:
            r = requests.get(BASE_URL, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "lxml")
            job_items = soup.select("li.feature, ul.jobs li")
            for item in job_items:
                title_el = item.select_one("span.title")
                company_el = item.select_one("span.company")
                region_el = item.select_one("span.region")
                link_el = item.select_one("a[href]")

                title = title_el.get_text(strip=True) if title_el else ""
                company = company_el.get_text(strip=True) if company_el else ""
                region = region_el.get_text(strip=True) if region_el else ""

                if not any(k in title.lower() for k in KEYWORDS):
                    continue

                href = link_el["href"] if link_el else None
                if href and href.startswith("/"):
                    href = f"https://weworkremotely.com{href}"

                raw = f"{title}\n{company}\n{region}\nRemote"
                posts.append({
                    "raw_text": raw,
                    "post_url": href,
                    "job_title": title,
                    "company_name": company,
                    "platform": self.platform,
                    "fetched_at": datetime.utcnow(),
                    "is_remote": True,
                    "pre_mode_hint": "B",
                })
            time.sleep(2)
        except Exception as e:
            logger.error(f"[weworkremotely] failed: {e}")
        return posts
