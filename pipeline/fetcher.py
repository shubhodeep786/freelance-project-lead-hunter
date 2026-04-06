"""
Base fetcher module — defines the abstract contract all platform fetchers must
implement, plus shared helpers (async wrapper, safe error-handling fetch).

Usage
-----
Subclass :class:`BaseFetcher`, set ``platform``, and implement :meth:`fetch`.

Example::

    class LinkedInFetcher(BaseFetcher):
        platform = "linkedin"

        def fetch(self) -> list:
            # ... scraping / API logic ...
            return [
                {
                    "raw_text": "...",
                    "post_url": "https://linkedin.com/posts/...",
                    "platform": self.platform,
                    "fetched_at": datetime.utcnow().isoformat(),
                }
            ]
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List

from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential  # noqa: F401 (re-exported for subclasses)


class BaseFetcher(ABC):
    """
    Abstract base class for all platform-specific post fetchers.

    Every concrete fetcher must:
    - Set the class attribute ``platform`` to a short platform identifier
      (e.g. ``"linkedin"``, ``"facebook"``, ``"reddit"``).
    - Implement :meth:`fetch` to return a list of raw post dicts.

    Each returned dict must contain **at minimum**:
        raw_text   (str)              — the full text body of the post
        post_url   (str)              — canonical URL of the post
        platform   (str)              — same as ``self.platform``
        fetched_at (str)              — ISO-8601 UTC timestamp string

    Additional keys (author, likes, images, etc.) are allowed and will be
    forwarded through the pipeline without modification.
    """

    platform: str = "base"

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def fetch(self) -> List[Dict[str, Any]]:
        """
        Fetch raw posts from the platform.

        Returns
        -------
        list[dict]
            A list of raw post dicts.  Each dict must include at minimum:
            ``raw_text``, ``post_url``, ``platform``, ``fetched_at``.
        """

    # ------------------------------------------------------------------
    # Async wrapper
    # ------------------------------------------------------------------

    async def afetch(self) -> List[Dict[str, Any]]:
        """
        Async wrapper around :meth:`fetch`.

        Runs the synchronous :meth:`fetch` call in the default thread-pool
        executor so it does not block the event loop.

        Returns
        -------
        list[dict]
            Same as :meth:`fetch`.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.fetch)

    # ------------------------------------------------------------------
    # Error-safe fetch
    # ------------------------------------------------------------------

    def safe_fetch(self) -> List[Dict[str, Any]]:
        """
        Fetch posts with full error handling.

        Calls :meth:`fetch` and logs the outcome.  Never raises an exception —
        returns an empty list on any failure so the scheduler / dispatcher can
        continue without crashing.

        Returns
        -------
        list[dict]
            Posts returned by :meth:`fetch`, or ``[]`` on error.
        """
        try:
            results = self.fetch()
            logger.info(f"[{self.platform}] fetched {len(results)} posts")
            return results
        except Exception as exc:
            logger.error(f"[{self.platform}] fetch failed: {exc}")
            return []

    # ------------------------------------------------------------------
    # Helpers available to subclasses
    # ------------------------------------------------------------------

    @staticmethod
    def now_utc() -> str:
        """Return the current UTC time as an ISO-8601 string."""
        return datetime.now(timezone.utc).isoformat()

    def build_post(
        self,
        raw_text: str,
        post_url: str,
        **extra: Any,
    ) -> Dict[str, Any]:
        """
        Convenience factory for building a well-formed raw post dict.

        Parameters
        ----------
        raw_text:
            The full text body of the post.
        post_url:
            Canonical URL of the post.
        **extra:
            Any additional metadata to include (author, likes, images, etc.).

        Returns
        -------
        dict
            A dict with guaranteed ``raw_text``, ``post_url``, ``platform``,
            and ``fetched_at`` keys, plus any extras.
        """
        return {
            "raw_text": raw_text,
            "post_url": post_url,
            "platform": self.platform,
            "fetched_at": self.now_utc(),
            **extra,
        }
