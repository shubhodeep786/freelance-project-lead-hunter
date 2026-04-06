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

URLS = [
    "https://wellfound.com/role/r/mobile-engineer",
    "https://wellfound.com/role/r/flutter-developer",
    "https://wellfound.com/role/r/react-native-developer",
]


class WellfoundJobsFetcher(BaseFetcher):
    platform = "wellfound"

    def fetch(self) -> list:
        posts = []
        for url in URLS:
            try:
                headers = {
                    "User-Agent": _get_ua(),
                    "Accept-Language": "en-US,en;q=0.9",
                }
                r = requests.get(url, headers=headers, timeout=20)
                soup = BeautifulSoup(r.text, "lxml")

                # Wellfound uses React — grab what static HTML is available
                cards = soup.select("[data-test='StartupResult'], .styles_component__Ged0y, article")
                for card in cards:
                    title_el = card.select_one("a[href*='/jobs/'], h2, h3")
                    company_el = card.select_one(".text-brand-burgandy, .company-name, [data-test='company-name']")
                    location_el = card.select_one("[data-test='location'], .location")
                    salary_el = card.select_one("[data-test='compensation'], .salary")
                    link_el = card.select_one("a[href*='/jobs/']")

                    title = title_el.get_text(strip=True) if title_el else ""
                    company = company_el.get_text(strip=True) if company_el else ""
                    location = location_el.get_text(strip=True) if location_el else "Remote"
                    salary = salary_el.get_text(strip=True) if salary_el else None
                    href = link_el["href"] if link_el else url
                    if href and href.startswith("/"):
                        href = f"https://wellfound.com{href}"

                    if not title:
                        continue

                    raw = f"{title}\n{company}\n{location}\n{salary or ''}"
                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "job_title": title,
                        "company_name": company or None,
                        "location": location,
                        "rate_raw_text": salary,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "is_remote": "remote" in location.lower(),
                        "pre_mode_hint": "B",
                    })
                time.sleep(3)
            except Exception as e:
                logger.error(f"[wellfound] failed for {url}: {e}")
        return posts
