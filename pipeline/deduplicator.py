"""
Deduplication module — prevents the same post from being processed twice.

Uses two strategies:
1. Exact deduplication via MD5 hash of normalised text.
2. Near-duplicate detection via fuzzywuzzy string similarity on a rolling
   window of the last 100 seen texts.

A module-level singleton (_deduplicator) is provided so all callers share
the same seen-set for the lifetime of the process.

Public API
----------
check(text)         -> bool   True if exact OR near-duplicate
is_duplicate(text)  -> bool   True if exact duplicate (hash match)
is_near_duplicate(text, threshold=85) -> bool  True if fuzzy match found
compute_hash(text)  -> str    MD5 hex of normalised text
"""

from __future__ import annotations

import hashlib
import re
from collections import deque
from typing import Deque, Set

from loguru import logger

try:
    from thefuzz import fuzz  # type: ignore
    _FUZZY_AVAILABLE = True
except ImportError:
    try:
        from fuzzywuzzy import fuzz  # type: ignore
        _FUZZY_AVAILABLE = True
    except ImportError:
        logger.warning(
            "thefuzz is not installed — near-duplicate detection disabled. "
            "Install with: pip install thefuzz python-Levenshtein"
        )
        _FUZZY_AVAILABLE = False

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_MAX_SEEN = 50_000        # max exact hashes held in memory
_FUZZY_WINDOW = 100       # rolling window size for near-dup comparison


# ---------------------------------------------------------------------------
# URL regex (pre-compiled for speed)
# ---------------------------------------------------------------------------

_URL_RE = re.compile(
    r"https?://\S+|www\.\S+",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Core class
# ---------------------------------------------------------------------------

class Deduplicator:
    """
    Thread-safe-ish (no explicit locking) deduplication store.

    The seen_hashes set is bounded at *max_size* entries.  When the limit is
    reached, the oldest entry (tracked via *eviction_queue*) is removed before
    a new one is inserted.

    The *text_window* deque holds the last *fuzzy_window* raw-normalised
    texts so we can run ratio comparisons without storing everything.
    """

    def __init__(
        self,
        max_size: int = _MAX_SEEN,
        fuzzy_window: int = _FUZZY_WINDOW,
    ) -> None:
        self._max_size = max_size
        self._fuzzy_window = fuzzy_window
        self._seen_hashes: Set[str] = set()
        self._eviction_queue: Deque[str] = deque()   # hashes in insertion order
        self._text_window: Deque[str] = deque(maxlen=fuzzy_window)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    @staticmethod
    def compute_hash(text: str) -> str:
        """
        Normalise *text* and return its MD5 hex digest.

        Normalisation steps:
        1. Lowercase
        2. Strip leading / trailing whitespace
        3. Collapse internal whitespace runs to a single space
        4. Remove URLs
        """
        normalised = text.lower().strip()
        normalised = _URL_RE.sub("", normalised)
        normalised = re.sub(r"\s+", " ", normalised).strip()
        return hashlib.md5(normalised.encode("utf-8")).hexdigest()

    @staticmethod
    def _normalise(text: str) -> str:
        """Return the normalised form of *text* (used for fuzzy comparison)."""
        normalised = text.lower().strip()
        normalised = _URL_RE.sub("", normalised)
        normalised = re.sub(r"\s+", " ", normalised).strip()
        return normalised

    # ------------------------------------------------------------------
    # Deduplication checks
    # ------------------------------------------------------------------

    def is_duplicate(self, text: str) -> bool:
        """
        Check whether *text* is an exact duplicate.

        If it is NOT a duplicate, register it (hash + normalised text) so
        future calls can detect it.

        Returns
        -------
        bool
            True  → already seen (duplicate, skip it).
            False → new post (not a duplicate, registered).
        """
        h = self.compute_hash(text)
        if h in self._seen_hashes:
            logger.debug(f"[dedup] exact duplicate detected (hash={h[:8]})")
            return True

        # Register the new hash.
        if len(self._seen_hashes) >= self._max_size:
            # Evict the oldest entry.
            oldest = self._eviction_queue.popleft()
            self._seen_hashes.discard(oldest)

        self._seen_hashes.add(h)
        self._eviction_queue.append(h)

        # Also store the normalised text for fuzzy comparison.
        self._text_window.append(self._normalise(text))

        return False

    def is_near_duplicate(self, text: str, threshold: int = 85) -> bool:
        """
        Compare *text* against the last *fuzzy_window* seen texts using
        fuzz.ratio().  Returns True if any stored text scores >= *threshold*.

        If fuzzywuzzy is not installed, always returns False.

        Note: this method does NOT register *text* — call :meth:`is_duplicate`
        first (or use :meth:`check`) to ensure registration.
        """
        if not _FUZZY_AVAILABLE:
            return False

        normalised = self._normalise(text)
        for stored in self._text_window:
            score = fuzz.ratio(normalised, stored)
            if score >= threshold:
                logger.debug(
                    f"[dedup] near-duplicate detected (fuzz.ratio={score}, "
                    f"threshold={threshold})"
                )
                return True
        return False

    def check(self, text: str) -> bool:
        """
        Return True if *text* is an exact OR near-duplicate.

        Order of operations:
        1. Run fuzzy check first (before registering, so we compare against
           genuinely *previous* texts).
        2. Run exact-hash check (which also registers the text if new).

        Returns
        -------
        bool
            True  → duplicate (should be skipped).
            False → new, unique post.
        """
        if self.is_near_duplicate(text):
            # Still register the hash so subsequent calls treat it as exact-dup.
            self.is_duplicate(text)
            return True

        return self.is_duplicate(text)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_deduplicator = Deduplicator()


# ---------------------------------------------------------------------------
# Module-level convenience wrappers
# ---------------------------------------------------------------------------

def compute_hash(text: str) -> str:
    """Compute and return the normalised MD5 hex digest for *text*."""
    return Deduplicator.compute_hash(text)


def is_duplicate(text: str) -> bool:
    """Check for an exact duplicate using the module-level singleton."""
    return _deduplicator.is_duplicate(text)


def is_near_duplicate(text: str, threshold: int = 85) -> bool:
    """Check for a near-duplicate using the module-level singleton."""
    return _deduplicator.is_near_duplicate(text, threshold=threshold)


def check(text: str) -> bool:
    """Return True if *text* is an exact OR near-duplicate (module singleton)."""
    return _deduplicator.check(text)
