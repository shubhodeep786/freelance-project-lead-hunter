import praw, os, time
from loguru import logger
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

MODE_A_SUBREDDITS = [
    "forhire", "startups", "entrepreneur",
    "androiddev", "iOSProgramming", "reactnative", "FlutterDev",
]

MODE_A_KEYWORDS = [
    "mvp", "need developer", "hire developer", "build app",
    "budget", "agency", "build my app", "build an app",
    "need to build", "app idea", "willing to pay",
    "looking for developer", "need to hire",
]


class RedditLeadFetcher(BaseFetcher):
    platform = "reddit"

    def __init__(self):
        self._reddit = None

    def _get_reddit(self):
        if self._reddit is None:
            self._reddit = praw.Reddit(
                client_id=os.getenv("REDDIT_CLIENT_ID"),
                client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
                username=os.getenv("REDDIT_USERNAME"),
                password=os.getenv("REDDIT_PASSWORD"),
                user_agent=os.getenv("REDDIT_USER_AGENT", "mvp_scraper/3.0 by /u/yourusername"),
            )
        return self._reddit

    def fetch(self) -> list:
        posts = []
        if not os.getenv("REDDIT_CLIENT_ID"):
            logger.warning("[reddit] REDDIT_CLIENT_ID not set — skipping")
            return posts

        reddit = self._get_reddit()
        seen_ids: set = set()

        for sub_name in MODE_A_SUBREDDITS:
            try:
                subreddit = reddit.subreddit(sub_name)
                for post in subreddit.new(limit=100):
                    if post.id in seen_ids:
                        continue
                    seen_ids.add(post.id)
                    full_text = f"{post.title}\n{post.selftext}"
                    if not any(k in full_text.lower() for k in MODE_A_KEYWORDS):
                        continue
                    posts.append({
                        "raw_text": full_text,
                        "post_url": f"https://reddit.com{post.permalink}",
                        "poster_name": str(post.author) if post.author else None,
                        "platform": self.platform,
                        "subreddit": sub_name,
                        "fetched_at": post.created_utc,
                        "post_flair": post.link_flair_text,
                        "upvotes": post.score,
                        "pre_mode_hint": "A",
                    })
                time.sleep(1)
            except Exception as e:
                logger.error(f"[reddit] r/{sub_name} failed: {e}")

        return posts
