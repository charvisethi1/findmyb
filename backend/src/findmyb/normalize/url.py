"""URL canonicalisation."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_OTHER_SCHEME = re.compile(r"^(?!https?:)[a-z][a-z0-9+.-]*:(?!//|\d)", re.IGNORECASE)
_TRACKING_PREFIXES = ("utm_", "mc_", "_hs")
_TRACKING_KEYS = frozenset({"fbclid", "gclid", "dclid", "msclkid", "igshid", "ref", "ref_src", "si"})


def canonicalize_url(raw: str | None) -> str | None:
    """Lower-case scheme/host, default to https, drop fragments, tracking params and default ports."""
    if not raw:
        return None
    raw = raw.strip()
    if not raw or " " in raw:
        return None
    if _OTHER_SCHEME.match(raw):  # mailto:, tel:, javascript:, whatsapp: ...
        return None
    if "://" not in raw:
        raw = "https://" + raw.lstrip("/")
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https") or not parts.hostname or "." not in parts.hostname:
        return None
    if "@" in parts.netloc:  # credentials in a business URL are never legitimate
        return None
    host = parts.hostname.lower().rstrip(".")
    port = parts.port
    netloc = host if port in (None, 80, 443) else f"{host}:{port}"
    query = urlencode(
        sorted(
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k.lower() not in _TRACKING_KEYS and not k.lower().startswith(_TRACKING_PREFIXES)
        )
    )
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), netloc, path, query, ""))


def registrable_domain(url: str | None) -> str | None:
    """Host without a leading 'www.' (good enough for blocking; no public-suffix lookup)."""
    if not url:
        return None
    host = urlsplit(url).hostname
    return host.lower().removeprefix("www.") if host else None
