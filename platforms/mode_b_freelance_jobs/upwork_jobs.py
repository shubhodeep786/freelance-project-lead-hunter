import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

RSS_URLS = [
    "https://www.upwork.com/ab/feed/jobs/rss?q=flutter+developer&sort=recency&paging=0%3B10",
    "https://www.upwork.com/ab/feed/jobs/rss?q=react+native+developer&sort=recency&paging=0%3B10",
    "https://www.upwork.com/ab/feed/jobs/rss?q=mobile+app+developer&sort=recency&paging=0%3B10",
]
KEYWORDS = {"flutter", "react native", "mobile", "android", "ios", "dart"}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RSS reader)",
    "Accept": "application/rss+xml, application/xml, text/xml",
}


class UpworkFetcher(BaseFetcher):
    platform = "upwork"

    def fetch(self) -> list:
        posts = []
        seen_links: set = set()
        for rss_url in RSS_URLS:
            try:
                r = requests.get(rss_url, headers=HEADERS, timeout=15)
                r.raise_for_status()
                root = ET.fromstring(r.content)
                ns = {"atom": "http://www.w3.org/2005/Atom"}
                channel = root.find("channel")
                if channel is None:
                    continue
                for item in channel.findall("item"):
                    title = (item.findtext("title") or "").strip()
                    link = (item.findtext("link") or "").strip()
                    description = (item.findtext("description") or "").strip()
                    pub_date_str = item.findtext("pubDate")

                    if link in seen_links:
                        continue
                    seen_links.add(link)

                    combined = f"{title} {description}".lower()
                    if not any(k in combined for k in KEYWORDS):
                        continue

                    try:
                        fetched_at = parsedate_to_datetime(pub_date_str) if pub_date_str else datetime.utcnow()
                    except Exception:
                        fetched_at = datetime.utcnow()

                    raw = f"{title}\n{description[:300]}"
                    posts.append({
                        "raw_text": raw,
                        "post_url": link,
                        "job_title": title,
                        "platform": self.platform,
                        "fetched_at": fetched_at,
                        "pre_mode_hint": "B",
                    })
            except Exception as e:
                logger.error(f"[upwork] RSS feed failed ({rss_url}): {e}")
        return posts
