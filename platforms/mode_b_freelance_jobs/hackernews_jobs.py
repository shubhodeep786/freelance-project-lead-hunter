import requests
from datetime import datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

ALGOLIA_BASE = "https://hn.algolia.com/api/v1/search"
TECH_KEYWORDS = {"flutter", "react native", "mobile developer", "mobile engineer", "android", "ios developer"}
PERM_KEYWORDS = {"full-time", "full time", "permanent", "salary"}

QUERY_URL = (
    f"{ALGOLIA_BASE}?query=flutter+OR+%22react+native%22+OR+%22mobile+developer%22"
    "&tags=comment,story_by_whoishiring&hitsPerPage=100"
)

HEADERS = {"User-Agent": "mvp-lead-hunter/3.0"}


class HackerNewsJobsFetcher(BaseFetcher):
    platform = "hackernews"

    def fetch(self) -> list:
        posts = []
        try:
            r = requests.get(QUERY_URL, headers=HEADERS, timeout=15)
            r.raise_for_status()
            hits = r.json().get("hits", [])
            for hit in hits:
                text = hit.get("comment_text") or hit.get("story_text") or ""
                if not text or len(text) < 30:
                    continue
                text_lower = text.lower()
                if not any(k in text_lower for k in TECH_KEYWORDS):
                    continue

                # Classify as B or BC based on perm signals
                is_perm = any(k in text_lower for k in PERM_KEYWORDS)
                hint = "BC" if is_perm else "B"

                obj_id = hit.get("objectID", "")
                posts.append({
                    "raw_text": text,
                    "post_url": f"https://news.ycombinator.com/item?id={obj_id}",
                    "platform": self.platform,
                    "fetched_at": datetime.utcnow(),
                    "pre_mode_hint": hint,
                })
        except Exception as e:
            logger.error(f"[hackernews] fetch failed: {e}")
        return posts
