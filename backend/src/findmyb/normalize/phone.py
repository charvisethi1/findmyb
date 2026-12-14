"""Phone numbers to E.164 (`phonenumbers`)."""

from __future__ import annotations

import re

import phonenumbers

_SPLIT = re.compile(r"[;,/|]|\s{2,}|\bor\b", re.IGNORECASE)


def to_e164(raw: str, default_region: str = "IN") -> str | None:
    """Return the E.164 form of one phone number, or None if it is not a valid number."""
    raw = raw.strip()
    if not raw:
        return None
    try:
        parsed = phonenumbers.parse(raw, default_region)
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(parsed):
        return None
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def parse_phones(raw: str | None, default_region: str = "IN") -> list[str]:
    """Split a free-text field that may hold several numbers; return unique valid E.164 numbers."""
    if not raw:
        return []
    out: list[str] = []
    for part in _SPLIT.split(raw):
        e164 = to_e164(part, default_region)
        if e164 and e164 not in out:
            out.append(e164)
    if not out:  # e.g. "011 2345 6789" split wrongly on double spaces
        e164 = to_e164(raw, default_region)
        if e164:
            out.append(e164)
    return out
