import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

URLS = [
    "https://www.naukri.com/flutter-developer-jobs",
    "https://www.naukri.com/react-native-developer-jobs",
    "https://www.naukri.com/mobile-developer-jobs",
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class NaukriFetcher(BaseFetcher):
    platform = "naukri"

    def fetch(self) -> list:
        posts = []
        seen_urls: set = set()
        for url in URLS:
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")
                cards = soup.select(".jobTuple, .cust-job-tuple, article.jobTupleHeader")
                for card in cards:
                    title_el = card.select_one(".title a, a.title, .jobTitle a")
                    company_el = card.select_one(".companyInfo a, .company-name, .subTitle")
                    location_el = card.select_one(".location, .locWdth, li.location")
                    salary_el = card.select_one(".salary, .sal")
                    exp_el = card.select_one(".experience, .expwdth")

                    title = title_el.get_text(strip=True) if title_el else ""
                    company = company_el.get_text(strip=True) if company_el else None
                    location = location_el.get_text(strip=True) if location_el else None
                    salary = salary_el.get_text(strip=True) if salary_el else None
                    experience = exp_el.get_text(strip=True) if exp_el else None
                    href = title_el["href"] if title_el and title_el.get("href") else None

                    if href in seen_urls:
                        continue
                    seen_urls.add(href or title)

                    if not title:
                        continue

                    raw = (
                        f"{title}\n{company or ''}\n{location or ''}\n"
                        f"{salary or ''}\n{experience or ''}\nFull-time"
                    )
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "company_name": company,
                        "location": location,
                        "salary_raw_text": salary,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "region": "South Asia",
                        "pre_mode_hint": "C",
                    })
                time.sleep(2)
            except Exception as e:
                logger.error(f"[naukri] failed for {url}: {e}")
        return posts
