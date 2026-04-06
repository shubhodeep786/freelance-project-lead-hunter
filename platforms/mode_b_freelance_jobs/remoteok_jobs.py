import requests, time
from datetime import datetime
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

TECH_TAGS = {
    "flutter", "react-native", "mobile", "android", "ios",
    "react", "node", "python", "typescript", "javascript",
    "dart", "swift", "kotlin",
}

HEADERS = {"User-Agent": "mvp-lead-hunter/3.0 (contact@youragency.com)"}


class RemoteOKFetcher(BaseFetcher):
    platform = "remoteok"
    API_URL = "https://remoteok.com/api"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
    def _get_jobs(self):
        r = requests.get(self.API_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
        return r.json()

    def fetch(self) -> list:
        posts = []
        try:
            data = self._get_jobs()
            time.sleep(2)
            for job in data:
                if not isinstance(job, dict) or "position" not in job:
                    continue
                tags = [t.lower() for t in (job.get("tags") or [])]
                if not any(t in TECH_TAGS for t in tags):
                    continue
                raw = (
                    f"{job.get('position', '')}\n"
                    f"{job.get('company', '')}\n"
                    f"{job.get('description', '')[:400]}\n"
                    f"Tags: {', '.join(tags)}"
                )
                posts.append({
                    "raw_text": raw,
                    "post_url": job.get("url"),
                    "job_title": job.get("position"),
                    "company_name": job.get("company"),
                    "platform": self.platform,
                    "fetched_at": datetime.utcnow(),
                    "salary_raw_text": job.get("salary"),
                    "is_remote": True,
                    "pre_mode_hint": "B",
                })
        except Exception as e:
            logger.error(f"[remoteok] failed: {e}")
        return posts
