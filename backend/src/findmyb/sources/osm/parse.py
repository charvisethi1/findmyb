"""Turn Overpass JSON elements into RawBusinessRefs, keeping only business-like features."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from findmyb.sources.base import RawBusinessRef

# Amenity values that are businesses (most amenities — benches, toilets, parking — are not).
BUSINESS_AMENITIES = frozenset(
    {
        "restaurant", "cafe", "fast_food", "bar", "pub", "biergarten", "ice_cream", "food_court",
        "bank", "bureau_de_change", "money_transfer", "pharmacy", "clinic", "dentist", "doctors",
        "hospital", "veterinary", "cinema", "theatre", "nightclub", "arts_centre", "car_wash",
        "car_rental", "bicycle_rental", "fuel", "charging_station", "driving_school",
        "language_school", "music_school", "coworking_space", "internet_cafe", "marketplace",
        "studio", "events_venue", "conference_centre", "childcare", "dojo",
    }
)  # fmt: skip
BUSINESS_TOURISM = frozenset({"hotel", "guest_house", "hostel", "motel", "apartment", "gallery"})
BUSINESS_LEISURE = frozenset({"fitness_centre", "sports_centre", "dance", "escape_game", "bowling_alley", "spa"})
BUSINESS_KEYS = ("shop", "office", "craft", "healthcare")  # any value counts
_SKIP_VALUES = frozenset({"no", "vacant", "disused", "government", "yes;no"})

CATEGORY_HINT_KEYS = (
    "shop", "amenity", "office", "craft", "healthcare", "tourism", "leisure", "cuisine", "brand",
    "operator", "diet:vegetarian", "healthcare:speciality", "sport", "clothes", "takeaway", "delivery",
)  # fmt: skip


def is_business(tags: Mapping[str, str]) -> bool:
    if not tags.get("name") or tags.get("disused") == "yes" or "disused:shop" in tags:
        return False
    if any(tags.get(k) and tags[k] not in _SKIP_VALUES for k in BUSINESS_KEYS):
        return True
    return (
        tags.get("amenity") in BUSINESS_AMENITIES
        or tags.get("tourism") in BUSINESS_TOURISM
        or tags.get("leisure") in BUSINESS_LEISURE
    )


def _first(tags: Mapping[str, str], *keys: str) -> str | None:
    for k in keys:
        v = tags.get(k)
        if v and v.strip():
            return v.strip()
    return None


def element_to_ref(el: Mapping[str, Any]) -> RawBusinessRef | None:
    tags: Mapping[str, str] = el.get("tags") or {}
    if not is_business(tags):
        return None
    etype, eid = el["type"], el["id"]
    if "lat" in el:
        lat, lon = float(el["lat"]), float(el["lon"])
    elif "center" in el:
        lat, lon = float(el["center"]["lat"]), float(el["center"]["lon"])
    else:
        return None

    phones = tuple(
        v for k in ("phone", "contact:phone", "mobile", "contact:mobile", "phone:mobile") if (v := tags.get(k))
    )
    socials = {
        net: v
        for net in ("facebook", "instagram", "twitter", "youtube", "linkedin")
        if (v := _first(tags, f"contact:{net}", net))
    }
    address = {k.removeprefix("addr:"): v for k, v in tags.items() if k.startswith("addr:")}
    return RawBusinessRef(
        source="osm",
        external_id=f"{etype}/{eid}",
        name=tags.get("name:en") or tags["name"],
        lat=lat,
        lon=lon,
        source_url=f"https://www.openstreetmap.org/{etype}/{eid}",
        version=str(el.get("version")) if el.get("version") is not None else None,
        website=_first(tags, "website", "contact:website", "url", "brand:website"),
        phones=phones,
        email=_first(tags, "email", "contact:email"),
        whatsapp=_first(tags, "contact:whatsapp", "whatsapp"),
        opening_hours=_first(tags, "opening_hours"),
        address=address,
        socials=socials,
        attributes={k: tags[k] for k in CATEGORY_HINT_KEYS if k in tags},
    )
