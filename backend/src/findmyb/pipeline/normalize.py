"""Normalize stage: RawBusinessRef -> NormalizedRecord (pure, deterministic, unit-tested)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from findmyb.geo.geohash import encode
from findmyb.normalize.name import clean_name, normalize_name
from findmyb.normalize.phone import parse_phones, to_e164
from findmyb.normalize.url import canonicalize_url, registrable_domain
from findmyb.sources.base import RawBusinessRef

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
_ADDRESS_ORDER = ("housenumber", "unit", "floor", "street", "place", "suburb", "city", "state", "postcode")
# Hosts that are listings/social profiles, not the business's own website.
_NOT_OWN_SITE = re.compile(
    r"(^|\.)(facebook|instagram|twitter|x|linkedin|youtube|zomato|swiggy|justdial|google|goo|wa|whatsapp)\.(com|me|gl|in)$"
)


@dataclass(frozen=True)
class NormalizedRecord:
    source: str
    external_id: str
    name: str
    name_normalized: str
    lat: float | None
    lon: float | None
    geohash: str | None
    source_url: str | None = None
    version: str | None = None
    deleted: bool = False
    website: str | None = None
    domain: str | None = None
    phones: tuple[str, ...] = ()
    email: str | None = None
    whatsapp: str | None = None
    opening_hours: str | None = None
    address: dict[str, str] = field(default_factory=dict)
    address_text: str | None = None
    socials: dict[str, str] = field(default_factory=dict)
    attributes: dict[str, str] = field(default_factory=dict)

    def field_values(self) -> dict[str, Any]:
        """The business-describing fields (excludes bookkeeping like version/source_url)."""
        d = asdict(self)
        for k in ("source", "external_id", "source_url", "version", "deleted"):
            d.pop(k)
        d["phones"] = list(self.phones)
        return d

    def fields_hash(self) -> str:
        blob = json.dumps(self.field_values(), sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(blob.encode()).hexdigest()


def format_address(addr: dict[str, str]) -> str | None:
    if full := addr.get("full"):
        return full
    street = " ".join(p for p in (addr.get("housenumber"), addr.get("street")) if p)
    parts = [street, *(addr.get(k) for k in _ADDRESS_ORDER[3:])]
    seen: list[str] = []
    for p in parts:
        if p and p not in seen:
            seen.append(p)
    return ", ".join(seen) or None


def normalize_ref(ref: RawBusinessRef, region: str = "IN") -> NormalizedRecord:
    website = canonicalize_url(ref.website)
    if website and _NOT_OWN_SITE.search(registrable_domain(website) or ""):
        website = None  # a Facebook page is a social link, not a website
    phones: list[str] = []
    for raw in ref.phones:
        for p in parse_phones(raw, region):
            if p not in phones:
                phones.append(p)
    email = ref.email.strip().lower().removeprefix("mailto:") if ref.email else None
    address = {k: v.strip() for k, v in ref.address.items() if v and v.strip()}
    return NormalizedRecord(
        source=ref.source,
        external_id=ref.external_id,
        name=clean_name(ref.name),
        name_normalized=normalize_name(ref.name),
        lat=round(ref.lat, 7) if ref.lat is not None else None,
        lon=round(ref.lon, 7) if ref.lon is not None else None,
        geohash=encode(ref.lat, ref.lon, 9) if ref.lat is not None and ref.lon is not None else None,
        source_url=ref.source_url,
        version=ref.version,
        deleted=ref.deleted,
        website=website,
        domain=registrable_domain(website),
        phones=tuple(phones),
        email=email if email and _EMAIL_RE.match(email) else None,
        whatsapp=to_e164(ref.whatsapp, region) if ref.whatsapp else None,
        opening_hours=ref.opening_hours.strip() if ref.opening_hours else None,
        address=address,
        address_text=format_address(address),
        socials={k: u for k, v in ref.socials.items() if (u := canonicalize_url(v))},
        attributes=dict(ref.attributes),
    )
