import requests, time
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

URLS = [
    "https://www.indiehackers.com/group/developers-for-hire",
    "https://www.indiehackers.com/group/looking-to-build",
    "https://www.indiehackers.com/posts",
]

KEYWORDS = ["developer", "build", "hire", "app", "mvp", "agency", "contract", "freelance"]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


class IndieHackersFetcher(BaseFetcher):
    platform = "indiehackers"

    def fetch(self) -> list:
        posts = []
        for url in URLS:
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(r.text, "lxml")

                # Try multiple possible selectors
                cards = (
                    soup.select(".post-preview")
                    or soup.select("article")
                    or soup.select(".feed-item")
                )

                for card in cards:
                    title_el = card.select_one("h2, h3, .post-preview__title, .feed-item__title")
                    excerpt_el = card.select_one("p, .post-preview__body, .feed-item__body")
                    link_el = card.select_one("a[href]")

                    title = title_el.get_text(strip=True) if title_el else ""
                    excerpt = excerpt_el.get_text(strip=True) if excerpt_el else ""
                    raw = f"{title}\n{excerpt}".strip()

                    if not raw or len(raw) < 10:
                        continue
                    if not any(k in raw.lower() for k in KEYWORDS):
                        continue

                    href = link_el["href"] if link_el else None
                    if href and href.startswith("/"):
                        href = f"https://www.indiehackers.com{href}"

                    posts.append({
                        "raw_text": raw,
                        "post_url": href,
                        "platform": self.platform,
                        "fetched_at": datetime.utcnow(),
                        "pre_mode_hint": "A",
                    })

                time.sleep(2)
            except Exception as e:
                logger.error(f"[indiehackers] failed for {url}: {e}")

        return posts
