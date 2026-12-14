"""Resolve a human area name ("Connaught Place, Delhi") to a crawlable bounding box."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlencode

import yaml

from findmyb.fetch.client import PoliteFetcher
from findmyb.geo.geohash import BBox
from findmyb.sources.base import Area

_BBOX_RE = re.compile(r"^bbox:\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)$")
MAX_AREA_DEG2 = 0.25  # ~55 km x 55 km: refuse accidental "all of India" crawls


class AreaNotFoundError(Exception):
    pass


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _key(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def load_gazetteer(data_dir: Path) -> dict[str, dict[str, Area]]:
    raw = yaml.safe_load((data_dir / "areas.yaml").read_text())
    out: dict[str, dict[str, Area]] = {}
    for region, areas in raw.items():
        for slug, spec in areas.items():
            area = Area(slug=slug, name=spec["names"][0].title(), bbox=BBox(*spec["bbox"]), region=region)
            for name in [slug, *spec["names"]]:
                out.setdefault(region, {})[_key(name)] = area
    return out


async def resolve_area(
    text: str, regions: list[str], data_dir: Path, fetcher: PoliteFetcher | None, nominatim_url: str
) -> Area:
    if m := _BBOX_RE.match(text.strip()):
        bbox = BBox(*(float(g) for g in m.groups()))
        return _checked(Area(slug="bbox-" + slugify(text[5:]), name=text, bbox=bbox, region=regions[0]))

    gazetteer = load_gazetteer(data_dir)
    for region in regions:
        if area := gazetteer.get(region, {}).get(_key(text)):
            return area

    if fetcher is None:
        raise AreaNotFoundError(text)
    # Nominatim usage policy: max 1 req/s, identifying UA, no bulk geocoding.
    params = {"q": text, "format": "jsonv2", "limit": "1", "countrycodes": ",".join(r.lower() for r in regions)}
    res = await fetcher.fetch(f"{nominatim_url}/search?{urlencode(params)}", respect_robots=False, min_interval_s=1.0)
    hits = json.loads(res.content) if res.status == 200 else []
    if not hits:
        raise AreaNotFoundError(text)
    s, n, w, e = (float(x) for x in hits[0]["boundingbox"])
    return _checked(Area(slug=slugify(text), name=text, bbox=BBox(s, w, n, e), region=regions[0]))


def _checked(area: Area) -> Area:
    b = area.bbox
    if (b.north - b.south) * (b.east - b.west) > MAX_AREA_DEG2:
        raise AreaNotFoundError(f"{area.name}: area too large for one bootstrap ({b}); split it up")
    return area
