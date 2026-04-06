import requests
from datetime import datetime
from loguru import logger
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

API_URL = "https://remotive.com/api/remote-jobs?category=software-dev&limit=100"
KEYWORDS = {"flutter", "react native", "mobile", "android", "ios", "javascript", "typescript", "python", "dart"}
HEADERS = {"User-Agent": "mvp-lead-hunter/3.0"}


class RemotiveFetcher(BaseFetcher):
    platform = "remotive"

    def fetch(self) -> list:
        posts = []
        try:
            r = requests.get(API_URL, headers=HEADERS, timeout=15)
            r.raise_for_status()
            jobs = r.json().get("jobs", [])
            for job in jobs:
                title = job.get("title", "")
                tags = [t.lower() for t in (job.get("tags") or [])]
                description = job.get("description", "")[:300]

                combined = f"{title} {' '.join(tags)}".lower()
                if not any(k in combined for k in KEYWORDS):
                    continue

                raw = f"{title}\n{job.get('company_name', '')}\n{description}\nRemote"
                posts.append({
                    "raw_text": raw,
                    "post_url": job.get("url"),
                    "job_title": title,
                    "company_name": job.get("company_name"),
                    "platform": self.platform,
                    "fetched_at": datetime.utcnow(),
                    "salary_raw_text": job.get("salary"),
                    "is_remote": True,
                    "pre_mode_hint": "B",
                })
        except Exception as e:
            logger.error(f"[remotive] failed: {e}")
        return posts
