import tweepy, os
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher

MODE_C_QUERIES = [
    '(#hiring OR "we are hiring") ("flutter developer" OR "react native" OR "mobile developer") "full-time" -is:retweet lang:en',
    '("senior developer" OR "lead developer") ("full time" OR "permanent") (hiring OR apply) -is:retweet lang:en',
    '("join our team" OR "open role") ("mobile" OR "flutter" OR "react native") (engineer OR developer) -is:retweet lang:en',
    '(#techjobs OR #remotejobs) ("flutter" OR "react native" OR "mobile engineer") "full-time" -is:retweet lang:en',
    '(UAE OR Dubai OR Saudi OR Riyadh) ("mobile developer" OR "flutter") "full-time" hiring -is:retweet',
]


class TwitterHiringFetcher(BaseFetcher):
    platform = "twitter_hiring"

    def __init__(self):
        self.client = tweepy.Client(
            bearer_token=os.getenv("X_BEARER_TOKEN"),
            wait_on_rate_limit=True,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=5, max=30))
    def _fetch_query(self, query):
        return self.client.search_recent_tweets(
            query=query,
            max_results=20,
            tweet_fields=["created_at", "author_id", "text", "public_metrics"],
            expansions=["author_id"],
            user_fields=["name", "username", "description", "verified"],
        )

    def fetch(self) -> list:
        posts = []
        if not os.getenv("X_BEARER_TOKEN"):
            logger.warning("[twitter_hiring] X_BEARER_TOKEN not set — skipping")
            return posts

        for query in MODE_C_QUERIES:
            try:
                response = self._fetch_query(query)
                if not response.data:
                    continue
                user_map = {u.id: u for u in (response.includes.get("users") or [])}
                for tweet in response.data:
                    user = user_map.get(tweet.author_id)
                    posts.append({
                        "raw_text": tweet.text,
                        "post_url": f"https://x.com/i/web/status/{tweet.id}",
                        "poster_name": user.name if user else None,
                        "company_name": user.name if user else None,
                        "platform": self.platform,
                        "fetched_at": tweet.created_at,
                        "pre_mode_hint": "C",
                    })
            except Exception as e:
                logger.error(f"[twitter_hiring] query failed: {e}")

        return posts
