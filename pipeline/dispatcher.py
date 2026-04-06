"""
Dispatcher module — orchestrates the full processing pipeline for a single post.

Flow
----
raw_post dict
    → deduplicator.check()          skip if duplicate
    → classifier.get_mode_list()    resolve active modes
    → llm_parser.parse_post()       structured extraction per mode
    → scorer.*()                    numeric quality scores per mode
    → storage.database.save()       persist to DB
    → alerts.notifier.send()        fire alert if score >= threshold
    → return final dict

Public API
----------
async def dispatch(raw_post, classification, session) -> Optional[dict]
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from loguru import logger

from pipeline import classifier as classifier_mod
from pipeline import deduplicator
from pipeline import llm_parser
from pipeline import scorer

# These modules are expected to exist in the project tree.
# Import lazily inside the function body so tests can mock them easily,
# but we import at module level here so missing modules raise at import time
# (gives fast feedback during development).
from storage import database
from alerts import notifier

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_ALERT_THRESHOLD = 70


def _alert_threshold() -> int:
    """Read the alert score threshold from the environment, defaulting to 70."""
    try:
        return int(os.environ.get("ALERT_SCORE_THRESHOLD", str(_DEFAULT_ALERT_THRESHOLD)))
    except (ValueError, TypeError):
        return _DEFAULT_ALERT_THRESHOLD


# ---------------------------------------------------------------------------
# Score dispatch helpers
# ---------------------------------------------------------------------------

def _score_for_mode(mode_letter: str, parsed: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """
    Call the appropriate scorer function for *mode_letter* (A / B / C).

    Returns an empty dict for unknown modes rather than raising.
    """
    if mode_letter == "A":
        return scorer.score_client_lead(parsed, raw_text)
    elif mode_letter == "B":
        return scorer.score_freelance_job(parsed, raw_text)
    elif mode_letter == "C":
        return scorer.score_permanent_job(parsed, raw_text)
    else:
        logger.warning(f"[dispatcher] unknown mode letter '{mode_letter}' — skipping scorer")
        return {}


def _build_lead_id(platform: str, raw_text: str, mode: str) -> str:
    """
    Generate a deterministic unique ID for a lead record.

    Format: ``{platform}_{md5[:8]}_{mode}``
    """
    from pipeline.deduplicator import compute_hash  # avoids circular at module level
    short_hash = compute_hash(raw_text)[:8]
    return f"{platform}_{short_hash}_{mode}"


# ---------------------------------------------------------------------------
# Main dispatcher
# ---------------------------------------------------------------------------

async def dispatch(
    raw_post: Dict[str, Any],
    classification: str,
    session: Any,
) -> Optional[Dict[str, Any]]:
    """
    Run a raw post through the complete processing pipeline.

    Parameters
    ----------
    raw_post:
        A dict that must contain at minimum:
            raw_text  (str)  — the original post body
            platform  (str)  — e.g. "linkedin", "facebook", "reddit"
            post_url  (str)  — canonical URL of the post
            fetched_at (str|datetime) — when the post was fetched
        Any additional keys are forwarded to the saved record.
    classification:
        Classification string returned by ``pipeline.classifier.classify``,
        e.g. "MODE_A", "MODE_AB", "IRRELEVANT".
    session:
        Database session object forwarded to ``storage.database`` calls.

    Returns
    -------
    dict or None
        The saved lead record on success, or None if the post was a
        duplicate or all scoring / saving attempts failed.
    """
    raw_text: str = raw_post.get("raw_text", "")
    platform: str = raw_post.get("platform", "unknown")

    if not raw_text:
        logger.warning(f"[dispatcher] empty raw_text received from platform={platform}")
        return None

    # ------------------------------------------------------------------
    # 1. Deduplication
    # ------------------------------------------------------------------
    if deduplicator.check(raw_text):
        logger.info(f"[dispatcher] duplicate post skipped (platform={platform})")
        return None

    # ------------------------------------------------------------------
    # 2. Resolve active mode list
    # ------------------------------------------------------------------
    mode_list: List[str] = classifier_mod.get_mode_list(classification)

    if not mode_list:
        logger.info(
            f"[dispatcher] classification={classification!r} yielded no modes — skipping"
        )
        return None

    # ------------------------------------------------------------------
    # 3–5. Parse + score each mode, then merge results
    # ------------------------------------------------------------------
    aggregated_parsed: Dict[str, Any] = {}
    aggregated_scores: Dict[str, Any] = {}
    all_signal_flags: List[str] = []
    composite_scores: List[float] = []

    for mode_letter in mode_list:
        mode_key = f"MODE_{mode_letter}"

        # 3. LLM parsing
        parsed = llm_parser.parse_post(raw_text, mode_letter)
        aggregated_parsed[mode_key] = parsed

        # 4. Scoring
        scores = _score_for_mode(mode_letter, parsed, raw_text)
        aggregated_scores[mode_key] = scores

        # Collect flags and composite scores.
        all_signal_flags.extend(scores.get("signal_flags", []))
        composite = scores.get("composite_score")
        if composite is not None:
            composite_scores.append(float(composite))

    # De-duplicate signal flags while preserving order.
    seen_flags: set = set()
    unique_flags: List[str] = []
    for flag in all_signal_flags:
        if flag not in seen_flags:
            seen_flags.add(flag)
            unique_flags.append(flag)

    # Overall composite is the max across all active modes (favour the best lead).
    overall_composite = int(max(composite_scores)) if composite_scores else 0

    # ------------------------------------------------------------------
    # 6. Build the final record
    # ------------------------------------------------------------------
    lead_id = _build_lead_id(platform, raw_text, classification)

    now_utc = datetime.now(timezone.utc).isoformat()

    primary_mode = mode_list[0] if mode_list else "B"
    # Use the correct PK field name per mode
    id_key = "lead_id" if primary_mode == "A" else "job_id"

    final_record: Dict[str, Any] = {
        id_key: lead_id,
        "source_platform": platform,
        "discovered_at": raw_post.get("fetched_at") or now_utc,
        "post_url": raw_post.get("post_url"),
        "raw_text": raw_text,
        "composite_score": overall_composite,
        "signal_flags": unique_flags,
    }

    # Merge parsed LLM data into final_record — aggregated_parsed is {mode_key: {field: val}}
    # Use the primary mode's parsed output as the canonical fields
    primary_mode_key = f"MODE_{primary_mode}"
    primary_parsed = aggregated_parsed.get(primary_mode_key, {})
    for k, v in primary_parsed.items():
        if k not in final_record:
            final_record[k] = v

    # Merge primary mode scores (flat fields like relevance_score, rate_score etc.)
    primary_scores = aggregated_scores.get(primary_mode_key, {})
    for k, v in primary_scores.items():
        if k not in final_record and k != "composite_score":
            final_record[k] = v

    # Carry over any extra metadata the fetcher attached.
    for key, value in raw_post.items():
        if key not in final_record and key not in ("raw_text", "post_url", "fetched_at", "platform", "pre_mode_hint"):
            final_record[key] = value

    # ------------------------------------------------------------------
    # 7. Persist to database
    # ------------------------------------------------------------------
    try:
        if primary_mode == "A":
            await database.save_lead(session, final_record)
        elif primary_mode == "B":
            await database.save_freelance_job(session, final_record)
        else:
            await database.save_permanent_job(session, final_record)
        saved_record = final_record
        logger.info(
            f"[dispatcher] saved lead id={lead_id} "
            f"composite={overall_composite} platform={platform}"
        )
    except Exception as db_err:
        logger.error(f"[dispatcher] DB save failed for id={lead_id}: {db_err}")
        return None

    # ------------------------------------------------------------------
    # 8. Alert if score meets threshold
    # ------------------------------------------------------------------
    threshold = _alert_threshold()
    if overall_composite >= threshold:
        try:
            await notifier.notify_if_worthy(saved_record)
            logger.info(
                f"[dispatcher] alert fired for id={lead_id} "
                f"(score={overall_composite} >= threshold={threshold})"
            )
        except Exception as alert_err:
            logger.error(f"[dispatcher] alert failed for id={lead_id}: {alert_err}")

    return saved_record
