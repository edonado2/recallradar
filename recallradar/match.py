"""Match recall records against a person's allergen profile."""

from rapidfuzz import fuzz

from .allergens import detect, is_undeclared

TERMINAL_STATUSES = {"Terminated", "Completed"}


def recall_matches(row: dict, profile: dict) -> str | None:
    """Return a human-readable reason when *row* matches *profile*, else None."""
    if row.get("status") in TERMINAL_STATUSES:
        return None

    text = f'{row.get("reason_for_recall", "")} {row.get("product_description", "")}'
    if not is_undeclared(text):
        return None

    found = sorted(set(detect(text)) & set(profile.get("allergens", [])))
    if not found:
        return None

    haystack = f'{row.get("product_description", "")} {row.get("recalling_firm", "")}'.lower()
    keywords = profile.get("keywords", [])
    if keywords and not any(fuzz.partial_ratio(str(k).lower(), haystack) >= 70 for k in keywords):
        return None

    state = profile.get("state", "").strip().upper()
    if state:
        locations = f'{row.get("state", "")} {row.get("distribution_pattern", "")}'.upper()
        if state not in locations:
            return None

    matched_keywords = [k for k in keywords if fuzz.partial_ratio(str(k).lower(), haystack) >= 70]
    parts = [f"Undeclared {', '.join(found)}"]
    if state:
        parts.append(f"distributed in {state}")
    if matched_keywords:
        parts.append(f"brand matched: {', '.join(matched_keywords)}")
    return "; ".join(parts)


def matching_recalls(rows: list[dict], profile: dict, limit: int = 100) -> list[dict]:
    results = []
    for row in rows:
        why = recall_matches(row, profile)
        if why:
            results.append({**row, "why": why})
    results.sort(key=lambda r: r.get("recall_initiation_date", ""), reverse=True)
    return results[:limit]
