"""OpenStreetMap via the Overpass API (bootstrap backbone)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any

from findmyb.fetch.client import PoliteFetcher
from findmyb.geo.geohash import BBox, clip, decode_bbox, tiles_for_bbox
from findmyb.sources.base import Area, RawBusinessRef, Source
from findmyb.sources.osm.parse import (
    BUSINESS_AMENITIES,
    BUSINESS_LEISURE,
    BUSINESS_TOURISM,
    element_to_ref,
)

TILE_PRECISION = 6  # ~1.2 km x 0.6 km cells: small queries, fine-grained checkpoints
QUERY_TIMEOUT_S = 90


def _alt(values: frozenset[str]) -> str:
    return "|".join(sorted(values))


def build_query(bbox: BBox) -> str:
    b = bbox.overpass()
    return (
        f"[out:json][timeout:{QUERY_TIMEOUT_S}];\n(\n"
        f'  nwr["name"]["shop"]({b});\n'
        f'  nwr["name"]["office"]({b});\n'
        f'  nwr["name"]["craft"]({b});\n'
        f'  nwr["name"]["healthcare"]({b});\n'
        f'  nwr["name"]["amenity"~"^({_alt(BUSINESS_AMENITIES)})$"]({b});\n'
        f'  nwr["name"]["tourism"~"^({_alt(BUSINESS_TOURISM)})$"]({b});\n'
        f'  nwr["name"]["leisure"~"^({_alt(BUSINESS_LEISURE)})$"]({b});\n'
        ");\nout center tags meta;\n"
    )


def parse_response(payload: dict[str, Any]) -> list[RawBusinessRef]:
    refs: dict[str, RawBusinessRef] = {}
    for el in payload.get("elements", []):
        ref = element_to_ref(el)
        if ref:
            refs[ref.external_id] = ref  # a feature can match several union branches
    return list(refs.values())


class OverpassSource(Source):
    name = "osm"

    def __init__(self, fetcher: PoliteFetcher, endpoint: str) -> None:
        self._fetcher = fetcher
        self._endpoint = endpoint

    @staticmethod
    def tiles(area: Area) -> list[str]:
        return tiles_for_bbox(area.bbox, TILE_PRECISION)

    async def fetch_tile(self, area: Area, tile: str) -> list[RawBusinessRef]:
        bbox = clip(decode_bbox(tile), area.bbox)
        # Official API: governed by its usage policy, not robots.txt (D-012). One query at a time.
        result = await self._fetcher.fetch(
            self._endpoint,
            method="POST",
            data={"data": build_query(bbox)},
            respect_robots=False,
            min_interval_s=2.0,
            timeout_s=QUERY_TIMEOUT_S + 30,
            backoff_base_s=15.0,  # public Overpass asks clients to back off generously when busy
        )
        if result.status != 200:
            raise RuntimeError(f"overpass returned HTTP {result.status}: {result.text[:200]}")
        return parse_response(json.loads(result.content))

    async def discover(self, area: Area) -> AsyncIterator[RawBusinessRef]:
        for tile in self.tiles(area):
            for ref in await self.fetch_tile(area, tile):
                yield ref

    def fetch_changes(self, since: datetime) -> AsyncIterator[RawBusinessRef]:
        raise NotImplementedError("OSM replication diffs arrive in milestone 5")
