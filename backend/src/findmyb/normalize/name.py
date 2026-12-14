"""Business-name cleaning for display and for matching."""

from __future__ import annotations

import re
import unicodedata

_LEGAL_SUFFIXES = re.compile(
    r"\b(pvt\.?\s*ltd\.?|private\s+limited|limited|ltd\.?|llp|inc\.?|co\.?|corp\.?|opc)\s*$", re.IGNORECASE
)
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)
_SPACES = re.compile(r"\s+")


def clean_name(raw: str) -> str:
    """Display form: NFKC, trimmed, collapsed whitespace. Keeps original casing."""
    return _SPACES.sub(" ", unicodedata.normalize("NFKC", raw)).strip(" -|·,")


def normalize_name(raw: str) -> str:
    """Match key: lower-case, no punctuation, no legal suffixes, '&' -> 'and'."""
    s = clean_name(raw).lower().replace("&", " and ")
    s = _NON_WORD.sub(" ", s)
    s = _SPACES.sub(" ", s).strip()
    prev = None
    while prev != s:
        prev = s
        s = _LEGAL_SUFFIXES.sub("", s).strip()
    return s
