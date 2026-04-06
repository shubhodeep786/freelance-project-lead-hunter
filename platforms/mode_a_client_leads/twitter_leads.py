"""
Twitter / X fetcher for Mode A (client leads).

Searches recent tweets using the Twitter API v2 (via tweepy) for signals
that someone is looking to hire a developer or build an app.

Environment variables required:
    X_BEARER_TOKEN  — Twitter / X API v2 bearer token.
"""

import os
import sys

import tweepy
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from pipeline.fetcher import BaseFetcher  # noqa: E402

# ---------------------------------------------------------------------------
# Search queries
# ---------------------------------------------------------------------------

MODE_A_QUERIES = [
    '("need developer" OR "need agency" OR "build my app") -is:retweet lang:en',
    '("app development" OR "mobile app") (budget OR hire OR freelancer) -is:retweet lang:en',
    '("MVP" OR "minimum viable product") ("build" OR "developer" OR "agency") -is:retweet lang:en',
    '(UAE OR Dubai OR Saudi OR Gulf) ("app" OR "developer") (need OR hire OR looking) -is:retweet',
    '"client requirement" developer -is:retweet',
    '"looking for" (Flutter OR "React Native" OR developer) -is:retweet lang:en',
]


# ---------------------------------------------------------------------------
# Fetcher
# ---------------------------------------------------------------------------

class TwitterLeadFetcher(BaseFetcher):
    """Fetch client-lead tweets from the Twitter v2 recent-search endpoint."""

    platform = "twitter"

    def __init__(self) -> None:
        self.client = tweepy.Client(
            bearer_token=os.getenv("X_BEARER_TOKEN"),
            wait_on_rate_limit=True,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=5, max=30))
    def _fetch_query(self, query: str) -> tweepy.Response:
        """Execute a single search query with automatic retry on transient errors."""
        response = self.client.search_recent_tweets(
            query=query,
            max_results=20,
            tweet_fields=["created_at", "author_id", "text", "public_metrics"],
            expansions=["author_id"],
            user_fields=["name", "username", "description", "public_metrics"],
        )
        return response

    # ------------------------------------------------------------------
    # BaseFetcher interface
    # ------------------------------------------------------------------

    def fetch(self) -> list:
        """
        Iterate over all MODE_A_QUERIES and collect matching tweets.

        Returns
        -------
        list[dict]
            Each dict contains: raw_text, post_url, poster_name, platform,
            fetched_at, engagement, pre_mode_hint.
        """
        posts = []

        if not os.getenv("X_BEARER_TOKEN"):
            logger.warning("[twitter] X_BEARER_TOKEN not set — skipping")
            return posts

        for query in MODE_A_QUERIES:
            try:
                response = self._fetch_query(query)

                if not response.data:
                    logger.debug(f"[twitter] no results for query: {query[:60]}")
                    continue

                # Build a user-id -> user object map from the includes.
                users_list = (response.includes or {}).get("users") or []
                user_map = {u.id: u for u in users_list}

                for tweet in response.data:
                    user = user_map.get(tweet.author_id)
                    metrics = tweet.public_metrics or {}

                    posts.append({
                        "raw_text": tweet.text,
                        "post_url": f"https://x.com/i/web/status/{tweet.id}",
                        "poster_name": user.name if user else None,
                        "poster_username": user.username if user else None,
                        "platform": self.platform,
                        "fetched_at": (
                            tweet.created_at.isoformat()
                            if tweet.created_at
                            else self.now_utc()
                        ),
                        "engagement": metrics.get("like_count", 0),
                        "retweet_count": metrics.get("retweet_count", 0),
                        "reply_count": metrics.get("reply_count", 0),
                        "matched_query": query,
                        "pre_mode_hint": "A",
                    })

            except Exception as exc:
                logger.error(
                    f"[twitter] query failed: {query[:60]!r} — {exc}"
                )

        logger.info(f"[twitter] collected {len(posts)} posts across {len(MODE_A_QUERIES)} queries")
        return posts
