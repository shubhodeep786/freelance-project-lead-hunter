"""
Scorer module — produces numeric quality scores for classified leads.

Three public functions:
    score_client_lead(parsed, raw_text)    -> dict   (MODE_A)
    score_freelance_job(parsed, raw_text)  -> dict   (MODE_B)
    score_permanent_job(parsed, raw_text)  -> dict   (MODE_C)

Every function returns a dict containing mode-specific sub-scores,
a composite_score (0-100 int), and a signal_flags list.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_STRONG_CURRENCIES = {"usd", "gbp", "eur", "aed"}
_MOBILE_STACK = {"flutter", "react native", "swift", "kotlin", "ionic", "xamarin", "android", "ios"}


def _raw_lower(raw_text: str) -> str:
    return raw_text.lower()


def _clamp(value: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, value))


def _currency_bonus(currency: Optional[str]) -> int:
    if currency and currency.lower() in _STRONG_CURRENCIES:
        return 10
    return 0


def _has_any(raw_lower: str, *phrases: str) -> bool:
    return any(p in raw_lower for p in phrases)


# ---------------------------------------------------------------------------
# MODE_A — Client lead scorer
# ---------------------------------------------------------------------------

def score_client_lead(parsed: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """
    Score a MODE_A (client lead) post.

    Parameters
    ----------
    parsed:
        Dict produced by the LLM parser for mode A.
    raw_text:
        Original raw post text.

    Returns
    -------
    dict with keys:
        intent_score, budget_score, fit_score, urgency_score,
        composite_score (all 0-100 ints), signal_flags (list[str]).
    """
    rl = _raw_lower(raw_text)
    signal_flags: List[str] = []

    # ---- intent_score ----
    intent = 0
    if "mvp" in rl:
        intent += 30
    if _has_any(rl, "need developer", "hire"):
        intent += 25
    if "build" in rl:
        intent += 20
    budget_amount: Optional[float] = parsed.get("budget_amount")
    if budget_amount:
        intent += 15
    email: Optional[str] = parsed.get("email")
    phone: Optional[str] = parsed.get("phone")
    if email or phone:
        intent += 10
    intent_score = _clamp(intent)

    # ---- budget_score ----
    if not budget_amount:
        budget_score = 0
    else:
        amt = float(budget_amount)
        if amt < 1_000:
            budget_score = 10
        elif amt < 5_000:
            budget_score = 30
        elif amt < 15_000:
            budget_score = 60
        elif amt < 30_000:
            budget_score = 80
        else:
            budget_score = 100
        budget_score = _clamp(budget_score + _currency_bonus(parsed.get("currency")))

    # ---- fit_score ----
    fit = 0
    project_type: Optional[str] = parsed.get("project_type", "")
    if project_type and project_type.lower() in {"mobile_app", "web_app", "saas"}:
        fit += 30
    tech_stack: List[str] = parsed.get("tech_stack_mentioned") or []
    tech_stack_lower = [t.lower() for t in tech_stack]
    if "flutter" in tech_stack_lower or "react native" in tech_stack_lower:
        fit += 20
    platforms: List[str] = parsed.get("platforms") or []
    platforms_lower = [p.lower() for p in platforms]
    if "ios" in platforms_lower or "android" in platforms_lower:
        fit += 20
    goal: Optional[str] = parsed.get("goal", "")
    if goal and goal.upper() == "MVP":
        fit += 15
    features: Any = parsed.get("features_requested")
    if features:
        fit += 15
    fit_score = _clamp(fit)

    # ---- urgency_score ----
    urgency = 0
    if _has_any(rl, "asap", "urgent", "immediately"):
        urgency += 40
    if _has_any(rl, "this week", "next week"):
        urgency += 30
    if "this month" in rl:
        urgency += 20
    timeline: Any = parsed.get("timeline_mentioned")
    if timeline:
        urgency += 10
    urgency_score = _clamp(urgency)

    # ---- composite ----
    composite_score = round(
        intent_score * 0.35
        + budget_score * 0.30
        + fit_score * 0.25
        + urgency_score * 0.10
    )

    # ---- signal_flags ----
    if budget_amount:
        signal_flags.append("budget_stated")
    if email or phone:
        signal_flags.append("contact_visible")
    if "mvp" in rl:
        signal_flags.append("mvp_keyword")
    if urgency_score > 50:
        signal_flags.append("urgent")
    if fit_score > 60:
        signal_flags.append("tech_fit")

    return {
        "intent_score": intent_score,
        "budget_score": budget_score,
        "fit_score": fit_score,
        "urgency_score": urgency_score,
        "composite_score": composite_score,
        "signal_flags": signal_flags,
    }


# ---------------------------------------------------------------------------
# MODE_B — Freelance / contract job scorer
# ---------------------------------------------------------------------------

def score_freelance_job(parsed: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """
    Score a MODE_B (freelance / contract job) post.

    Returns
    -------
    dict with keys:
        relevance_score, rate_score, urgency_score,
        composite_score (all 0-100 ints), signal_flags (list[str]).
    """
    rl = _raw_lower(raw_text)
    signal_flags: List[str] = []

    # ---- relevance_score ----
    relevance = 0
    skills_required: List[str] = parsed.get("skills_required") or []
    skills_lower = [s.lower() for s in skills_required]

    flutter_required = "flutter" in skills_lower
    rn_required = "react native" in skills_lower

    if flutter_required or rn_required:
        relevance += 40
    title: str = parsed.get("title", "") or ""
    if "mobile" in title.lower():
        relevance += 20
    work_model: str = (parsed.get("work_model") or "").lower()
    is_remote = work_model == "remote" or "remote" in rl
    if is_remote:
        relevance += 20
    experience_level: str = (parsed.get("experience_level") or "").lower()
    if "senior" in experience_level:
        relevance += 10
    preferred_skills: List[str] = parsed.get("preferred_skills") or []
    preferred_lower = {s.lower() for s in preferred_skills}
    overlap = preferred_lower & _MOBILE_STACK
    if overlap:
        relevance += 10
    relevance_score = _clamp(relevance)

    # ---- rate_score ----
    rate_amount: Optional[float] = parsed.get("rate_amount")
    rate_type: str = (parsed.get("rate_type") or "").lower()

    if not rate_amount:
        rate_score = 0
    else:
        amt = float(rate_amount)
        if "hour" in rate_type or "/hr" in rate_type or "hourly" in rate_type:
            if amt < 20:
                rate_score = 10
            elif amt < 50:
                rate_score = 40
            elif amt < 80:
                rate_score = 70
            elif amt < 120:
                rate_score = 90
            else:
                rate_score = 100
        else:
            # Monthly or unspecified — scale from a rough $1k-$15k/month range.
            if amt < 1_000:
                rate_score = 10
            elif amt < 3_000:
                rate_score = 40
            elif amt < 6_000:
                rate_score = 70
            elif amt < 10_000:
                rate_score = 90
            else:
                rate_score = 100
        rate_score = _clamp(rate_score + _currency_bonus(parsed.get("currency")))

    # ---- urgency_score ----
    urgency = 0
    if _has_any(rl, "immediately", "asap", "urgent"):
        urgency += 50
    if _has_any(rl, "start date", "starting"):
        # Approximate "within 2 weeks" heuristic via keyword presence.
        if _has_any(rl, "this week", "next week", "asap", "immediately"):
            urgency += 30
    contract_duration: Optional[str] = parsed.get("contract_duration") or ""
    if contract_duration:
        duration_lower = contract_duration.lower()
        if any(token in duration_lower for token in ("week", "days", "1 month", "one month")):
            urgency += 10
    urgency_score = _clamp(urgency)

    # ---- composite ----
    composite_score = round(
        relevance_score * 0.50
        + rate_score * 0.35
        + urgency_score * 0.15
    )

    # ---- signal_flags ----
    if flutter_required:
        signal_flags.append("flutter_required")
    if rn_required:
        signal_flags.append("rn_required")
    if is_remote:
        signal_flags.append("remote_confirmed")
    if rate_amount:
        signal_flags.append("rate_stated")
    if urgency_score >= 50 or _has_any(rl, "immediately", "asap", "urgent"):
        signal_flags.append("urgent_start")

    return {
        "relevance_score": relevance_score,
        "rate_score": rate_score,
        "urgency_score": urgency_score,
        "composite_score": composite_score,
        "signal_flags": signal_flags,
    }


# ---------------------------------------------------------------------------
# MODE_C — Permanent full-time job scorer
# ---------------------------------------------------------------------------

def score_permanent_job(parsed: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """
    Score a MODE_C (permanent full-time job) post.

    Returns
    -------
    dict with keys:
        relevance_score, compensation_score, company_score, growth_score,
        composite_score (all 0-100 ints), signal_flags (list[str]).
    """
    rl = _raw_lower(raw_text)
    signal_flags: List[str] = []

    # ---- relevance_score ----
    relevance = 0
    skills_required: List[str] = parsed.get("skills_required") or []
    skills_lower = [s.lower() for s in skills_required]

    flutter_required = "flutter" in skills_lower
    rn_required = "react native" in skills_lower

    if flutter_required or rn_required:
        relevance += 40
    title: str = (parsed.get("title") or "").lower()
    if "mobile" in title or "engineer" in title:
        relevance += 20
    work_model: str = (parsed.get("work_model") or "").lower()
    is_remote = work_model == "remote"
    if is_remote:
        relevance += 20
    seniority: str = (parsed.get("seniority") or "").lower()
    if "senior" in seniority or "lead" in seniority:
        relevance += 20
    relevance_score = _clamp(relevance)

    # ---- compensation_score ----
    salary_amount: Optional[float] = parsed.get("salary_amount")
    equity_offered: bool = bool(parsed.get("equity_offered"))

    if not salary_amount:
        compensation_score = 0
    else:
        amt = float(salary_amount)
        if amt < 30_000:
            compensation_score = 10
        elif amt < 60_000:
            compensation_score = 30
        elif amt < 100_000:
            compensation_score = 60
        elif amt < 150_000:
            compensation_score = 80
        else:
            compensation_score = 100
        if equity_offered:
            compensation_score += 15
        compensation_score = _clamp(
            compensation_score + _currency_bonus(parsed.get("currency"))
        )

    # ---- company_score ----
    company = 0
    company_name: Optional[str] = parsed.get("company_name")
    if company_name:
        company += 30
    company_size: str = (parsed.get("company_size") or "").lower()
    if company_size == "enterprise":
        company += 20
    visa_sponsorship: bool = bool(parsed.get("visa_sponsorship"))
    if visa_sponsorship:
        company += 20
    relocation_support: bool = bool(parsed.get("relocation_support"))
    if relocation_support:
        company += 15
    benefits_mentioned: List[str] = parsed.get("benefits_mentioned") or []
    if len(benefits_mentioned) >= 3:
        company += 15
    company_score = _clamp(company)

    # ---- growth_score ----
    growth = 0
    if seniority in {"lead", "principal", "director"}:
        growth += 30
    if equity_offered:
        growth += 25
    if _has_any(rl, "career growth", "learning"):
        growth += 20
    company_type: str = (parsed.get("company_type") or "").lower()
    if "startup" in company_type:
        growth += 15
    department: str = (parsed.get("department") or "").lower()
    if department == "engineering":
        growth += 10
    growth_score = _clamp(growth)

    # ---- composite ----
    composite_score = round(
        relevance_score * 0.35
        + compensation_score * 0.30
        + company_score * 0.20
        + growth_score * 0.15
    )

    # ---- signal_flags ----
    if salary_amount:
        signal_flags.append("salary_stated")
    if equity_offered:
        signal_flags.append("equity_offered")
    if visa_sponsorship:
        signal_flags.append("visa_sponsor")
    if is_remote:
        signal_flags.append("remote_ok")
    if relocation_support:
        signal_flags.append("relocation_support")
    if flutter_required:
        signal_flags.append("flutter_required")
    if rn_required:
        signal_flags.append("rn_required")

    return {
        "relevance_score": relevance_score,
        "compensation_score": compensation_score,
        "company_score": company_score,
        "growth_score": growth_score,
        "composite_score": composite_score,
        "signal_flags": signal_flags,
    }
