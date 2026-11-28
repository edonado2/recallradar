"""Detect the nine major US food allergens in free-text recall records."""

import re

PATTERNS = {
    "milk": r"\bmilk\b|\bdairy\b|\bcasein\b|\bwhey\b|\blactose\b",
    "egg": r"\begg(?:s|\b)|\bovalbumin\b",
    "peanut": r"\bpeanuts?\b",
    "tree nut": (
        r"\btree nuts?\b|\balmonds?\b|\bcashews?\b|\bwalnuts?\b|\bpecans?\b"
        r"|\bpistachios?\b|\bhazelnuts?\b|\bmacadamias?\b|\bbrazil nuts?\b"
    ),
    "wheat": r"\bwheat\b|\bgluten\b",
    "soy": r"\bsoy(?:bean)?s?\b",
    "fish": r"\bfish\b|\banchov(?:y|ies)\b|\bsalmon\b|\btuna\b",
    "shellfish": r"\bshellfish\b|\bshrimps?\b|\bcrabs?\b|\blobsters?\b|\bmollusks?\b",
    "sesame": r"\bsesame\b|\btahini\b",
}

ALLERGENS = tuple(PATTERNS)


def detect(text: str) -> list[str]:
    """Return the canonical allergens mentioned in *text*."""
    lowered = (text or "").lower()
    return [name for name, pattern in PATTERNS.items() if re.search(pattern, lowered)]


def is_undeclared(text: str) -> bool:
    """True when the recall cites an undeclared ingredient."""
    return "undeclared" in (text or "").lower()
