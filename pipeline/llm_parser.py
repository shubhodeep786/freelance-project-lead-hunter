"""
LLM parser module — extracts structured data from raw post text via LLMs.

Supports two backends:
    - Google Gemini (primary)      via google-generativeai
    - Anthropic Claude (fallback)  via anthropic

Each backend has automatic retry logic via tenacity.  The public entry point
is :func:`parse_post`, which tries Gemini first and falls back to Claude.

Public API
----------
parse_post(raw_text, mode) -> dict
parse_with_gemini(raw_text, mode) -> dict
parse_with_claude(raw_text, mode) -> dict
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict

from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

# ---------------------------------------------------------------------------
# System prompts — one per mode
# ---------------------------------------------------------------------------

MODE_A_SYSTEM = """
You are a lead extraction assistant. Your task is to parse social media posts
from clients who are looking to hire developers or agencies to build software.

Extract the following fields from the post and return a JSON object (no markdown,
no code fences — raw JSON only):

{
  "project_type": "<mobile_app|web_app|saas|other|null>",
  "goal": "<MVP|prototype|production|redesign|other|null>",
  "platforms": ["<ios|android|web|desktop>"],
  "tech_stack_mentioned": ["<flutter|react_native|swift|kotlin|…>"],
  "features_requested": ["<feature1>", "<feature2>"],
  "budget_amount": <number or null>,
  "currency": "<USD|GBP|EUR|AED|INR|other|null>",
  "timeline_mentioned": "<string or null>",
  "contact_method": "<dm|email|form|other|null>",
  "email": "<string or null>",
  "phone": "<string or null>",
  "poster_name": "<string or null>",
  "location": "<string or null>",
  "notes": "<any other relevant detail or null>"
}

Rules:
- Use null for any field you cannot determine from the post.
- Do not invent information not present in the post.
- budget_amount must be a raw number (e.g. 5000), not a string.
- Output only the JSON object — no explanation, no markdown.
""".strip()

MODE_B_SYSTEM = """
You are a job posting extraction assistant. Your task is to parse freelance or
contract job postings to extract structured information for a mobile developer.

Extract the following fields from the post and return a JSON object (no markdown,
no code fences — raw JSON only):

{
  "title": "<job title or null>",
  "company_name": "<company or poster name or null>",
  "skills_required": ["<skill1>", "<skill2>"],
  "preferred_skills": ["<skill1>"],
  "experience_level": "<junior|mid|senior|lead|any|null>",
  "work_model": "<remote|hybrid|onsite|null>",
  "contract_duration": "<string or null>",
  "rate_amount": <number or null>,
  "rate_type": "<hourly|daily|monthly|fixed|null>",
  "currency": "<USD|GBP|EUR|AED|INR|other|null>",
  "start_date": "<string or null>",
  "application_method": "<email|link|dm|platform|null>",
  "application_link": "<url or null>",
  "contact_email": "<string or null>",
  "location": "<string or null>",
  "notes": "<any other relevant detail or null>"
}

Rules:
- Use null for any field you cannot determine.
- rate_amount is a raw number (e.g. 75 for $75/hr).
- skills_required should include ALL explicitly listed technologies.
- Output only the JSON object — no explanation, no markdown.
""".strip()

MODE_C_SYSTEM = """
You are a permanent job posting extraction assistant. Your task is to parse
full-time employment postings for a mobile developer.

Extract the following fields from the post and return a JSON object (no markdown,
no code fences — raw JSON only):

{
  "title": "<job title or null>",
  "company_name": "<company name or null>",
  "company_size": "<startup|smb|enterprise|null>",
  "company_type": "<startup|agency|product|consultancy|other|null>",
  "department": "<engineering|product|design|other|null>",
  "seniority": "<junior|mid|senior|lead|principal|director|null>",
  "skills_required": ["<skill1>", "<skill2>"],
  "preferred_skills": ["<skill1>"],
  "work_model": "<remote|hybrid|onsite|null>",
  "salary_amount": <annual number or null>,
  "salary_period": "<annual|monthly|null>",
  "currency": "<USD|GBP|EUR|AED|INR|other|null>",
  "equity_offered": <true|false>,
  "benefits_mentioned": ["<benefit1>", "<benefit2>"],
  "visa_sponsorship": <true|false>,
  "relocation_support": <true|false>,
  "location": "<string or null>",
  "notice_period": "<string or null>",
  "application_link": "<url or null>",
  "contact_email": "<string or null>",
  "notes": "<any other relevant detail or null>"
}

Rules:
- Use null for unknown fields; use false (not null) for boolean fields.
- salary_amount should always be expressed as an annual figure.
  If a monthly salary is given, multiply by 12.
- Output only the JSON object — no explanation, no markdown.
""".strip()

_SYSTEM_PROMPTS: Dict[str, str] = {
    "A": MODE_A_SYSTEM,
    "B": MODE_B_SYSTEM,
    "C": MODE_C_SYSTEM,
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def _strip_code_fences(text: str) -> str:
    """Remove markdown code fences and return only the inner content."""
    match = _CODE_FENCE_RE.search(text)
    if match:
        return match.group(1).strip()
    return text.strip()


def _get_system_prompt(mode: str) -> str:
    """Return the system prompt for a single mode letter (A / B / C)."""
    mode_letter = mode.upper().replace("MODE_", "")
    # If multi-mode string like "AB", take only the first letter.
    if len(mode_letter) > 1:
        mode_letter = mode_letter[0]
    return _SYSTEM_PROMPTS.get(mode_letter, MODE_A_SYSTEM)


# ---------------------------------------------------------------------------
# Gemini backend
# ---------------------------------------------------------------------------

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
def parse_with_gemini(raw_text: str, mode: str) -> Dict[str, Any]:
    """
    Parse *raw_text* using Google Gemini via the REST API (no protobuf dependency).
    Uses gemini-1.5-flash-latest which is free at 60 req/min.
    """
    import requests as _requests

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY environment variable is not set")

    system_prompt = _get_system_prompt(mode)
    full_prompt = f"{system_prompt}\n\nPost to extract from:\n\n{raw_text}"

    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1024},
    }
    # Try models in order: 2.0-flash → 1.5-flash → 1.5-flash-8b
    models = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-flash-8b"]
    last_err: Exception = RuntimeError("no models tried")
    for model_name in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent?key={api_key}"
        )
        resp = _requests.post(url, json=payload, timeout=30)
        if resp.status_code == 429:
            last_err = Exception(f"Rate limited on {model_name}")
            continue  # try next model
        resp.raise_for_status()
        data = resp.json()
        raw_response = data["candidates"][0]["content"]["parts"][0]["text"]
        cleaned = _strip_code_fences(raw_response)
        parsed: Dict[str, Any] = json.loads(cleaned)
        return parsed
    raise last_err


# ---------------------------------------------------------------------------
# Claude backend
# ---------------------------------------------------------------------------

@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=2, max=8))
def parse_with_claude(raw_text: str, mode: str) -> Dict[str, Any]:
    """
    Parse *raw_text* using Anthropic Claude (claude-haiku-4-5).

    Retries up to 2 times with exponential back-off (2s → 8s).

    Parameters
    ----------
    raw_text:
        The original post body.
    mode:
        Mode string, e.g. "A", "B", "C", "MODE_A", "MODE_AB".

    Returns
    -------
    dict
        Parsed structured data.

    Raises
    ------
    Exception
        On API failure or JSON decode error (tenacity will retry).
    """
    import anthropic  # type: ignore  # noqa: PLC0415

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY environment variable is not set")

    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = _get_system_prompt(mode)

    message = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=1000,
        system=system_prompt,
        messages=[
            {"role": "user", "content": raw_text},
        ],
    )

    raw_response = message.content[0].text
    cleaned = _strip_code_fences(raw_response)
    parsed: Dict[str, Any] = json.loads(cleaned)
    return parsed


# ---------------------------------------------------------------------------
# Unified entry point
# ---------------------------------------------------------------------------

def parse_post(raw_text: str, mode: str) -> Dict[str, Any]:
    """
    Parse a post using the best available LLM backend.

    Attempts:
    1. Gemini (gemini-1.5-flash)   — up to 3 retries
    2. Claude (claude-haiku-4-5)   — up to 2 retries
    3. Returns {}                  — if both fail

    Parameters
    ----------
    raw_text:
        The original post body.
    mode:
        Mode string, e.g. "A", "MODE_B", "MODE_AB".

    Returns
    -------
    dict
        Parsed structured data, or {} if all backends fail.
    """
    # --- Try Gemini ---
    try:
        result = parse_with_gemini(raw_text, mode)
        logger.info(f"[llm_parser] parsed with Gemini (mode={mode})")
        return result
    except Exception as gemini_err:
        logger.warning(f"[llm_parser] Gemini failed (mode={mode}): {gemini_err}")

    # --- Fallback: Claude ---
    try:
        result = parse_with_claude(raw_text, mode)
        logger.info(f"[llm_parser] parsed with Claude fallback (mode={mode})")
        return result
    except Exception as claude_err:
        logger.error(f"[llm_parser] Claude fallback also failed (mode={mode}): {claude_err}")

    # --- Both failed ---
    logger.error(f"[llm_parser] all backends failed for mode={mode} — returning empty dict")
    return {}
