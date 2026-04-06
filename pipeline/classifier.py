"""
Classifier module — classifies raw post text into lead modes.

Modes:
    MODE_A  — client lead (someone needs something built)
    MODE_B  — freelance / contract job posting
    MODE_C  — permanent full-time job posting
    Combos  — MODE_AB, MODE_BC, MODE_AC, MODE_ABC
    IRRELEVANT
"""

from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# Signal lists
# ---------------------------------------------------------------------------

MODE_A_SIGNALS: List[str] = [
    "need developer",
    "looking for developer",
    "need agency",
    "build my app",
    "build an app",
    "mvp",
    "minimum viable product",
    "need to build",
    "app requirement",
    "client requirement",
    "looking for team",
    "mobile app development",
    "web app needed",
    "app idea",
    "budget:",
    "budget is",
    "willing to pay",
    "fixed price",
    "dm me",
    "contact me",
    "reach out",
    "interested developers",
    "share your portfolio",
    "send proposal",
]

MODE_B_SIGNALS: List[str] = [
    "we are hiring",
    "job opening",
    "now hiring",
    "open position",
    "contract role",
    "freelance opportunity",
    "remote contract",
    "looking for a developer",
    "seeking developer",
    "developer needed",
    "react native developer",
    "flutter developer",
    "mobile developer",
    "upwork",
    "freelancer.com",
    "contract to hire",
    "6 month contract",
    "rate:",
    "$/hr",
    "per hour",
    "monthly rate",
    "responsibilities:",
    "requirements:",
    "qualifications:",
    "apply now",
    "send your cv",
    "send your resume",
]

MODE_C_SIGNALS: List[str] = [
    "full-time",
    "full time",
    "permanent position",
    "permanent role",
    "join our team",
    "join us full-time",
    "salaried position",
    "employment opportunity",
    "annual salary",
    "yearly salary",
    "salary range",
    "base salary",
    "annual package",
    "ctc",
    "per annum",
    "p.a.",
    "health insurance",
    "dental",
    "pension",
    "401k",
    "pto",
    "paid leave",
    "stock options",
    "rsu",
    "esop",
    "equity package",
    "visa sponsorship",
    "relocation",
    "work permit",
    "right to work",
    "notice period",
    "probation period",
    "permanent contract",
    "apply on linkedin",
    "apply on indeed",
    "job description",
    "jd:",
    "role overview",
    "about the role",
    "what you'll do",
    "who you are",
    "what we offer",
    "benefits:",
    "perks:",
    "we offer:",
]

IRRELEVANT_SIGNALS: List[str] = [
    "tutorial",
    "how to learn",
    "learning resources",
    "beginner",
    "just finished building",
    "launched my app",
    "i built",
    "my portfolio",
    "open source",
    "github.com",
    "npm package",
]


# ---------------------------------------------------------------------------
# Core classification logic
# ---------------------------------------------------------------------------

def _count_hits(text: str, signals: List[str]) -> int:
    """Return the number of signal phrases found in *text* (case-insensitive)."""
    lowered = text.lower()
    return sum(1 for signal in signals if signal in lowered)


def classify(text: str) -> str:
    """
    Classify *text* into one of: MODE_A, MODE_B, MODE_C,
    MODE_AB, MODE_BC, MODE_AC, MODE_ABC, or IRRELEVANT.

    Parameters
    ----------
    text:
        The raw post body as a plain string.

    Returns
    -------
    str
        Classification label.
    """
    if not text or not text.strip():
        return "IRRELEVANT"

    a_hits = _count_hits(text, MODE_A_SIGNALS)
    b_hits = _count_hits(text, MODE_B_SIGNALS)
    c_hits = _count_hits(text, MODE_C_SIGNALS)
    irr_hits = _count_hits(text, IRRELEVANT_SIGNALS)

    has_a = a_hits >= 1
    has_b = b_hits >= 1
    has_c = c_hits >= 1
    any_mode_active = has_a or has_b or has_c

    # If 2+ irrelevant signals and no strong mode signal, call it irrelevant.
    if irr_hits >= 2 and not any_mode_active:
        return "IRRELEVANT"

    # No mode matched at all.
    if not any_mode_active:
        return "IRRELEVANT"

    # Build the label from active modes.
    active: List[str] = []
    if has_a:
        active.append("A")
    if has_b:
        active.append("B")
    if has_c:
        active.append("C")

    return "MODE_" + "".join(active)


def get_mode_list(classification: str) -> List[str]:
    """
    Convert a classification string into a list of individual mode letters.

    Examples
    --------
    >>> get_mode_list("MODE_AB")
    ['A', 'B']
    >>> get_mode_list("MODE_C")
    ['C']
    >>> get_mode_list("IRRELEVANT")
    []

    Parameters
    ----------
    classification:
        The classification string returned by :func:`classify`.

    Returns
    -------
    List[str]
        A list of mode letters (e.g. ``['A']``, ``['A', 'B']``).
        Returns an empty list for ``"IRRELEVANT"``.
    """
    if not classification.startswith("MODE_"):
        return []

    suffix = classification[len("MODE_"):]
    # Each character in the suffix is a mode letter (A, B, C).
    return [ch for ch in suffix if ch in {"A", "B", "C"}]
