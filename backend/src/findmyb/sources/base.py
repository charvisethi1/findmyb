"""The pluggable discovery-source interface.

Sources yield `RawBusinessRef`s: what one source says about one business, un-normalized.
Normalization, dedupe and categorization happen downstream and never inside a source.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime

from findmyb.geo.geohash import BBox


@dataclass(frozen=True)
class RawBusinessRef:
    source: str  # "osm" | "website" | "commoncrawl" | "places" | "submission"
    external_id: str  # stable id within the source, e.g. "node/123"
    name: str
    lat: float | None = None
    lon: float | None = None
    source_url: str | None = None
    version: str | None = None  # source-side revision, e.g. OSM element version
    deleted: bool = False  # the source says this record no longer exists
    website: str | None = None
    phones: tuple[str, ...] = ()
    email: str | None = None
    whatsapp: str | None = None
    opening_hours: str | None = None
    address: Mapping[str, str] = field(default_factory=dict)  # street, housenumber, city, postcode, ...
    socials: Mapping[str, str] = field(default_factory=dict)  # facebook -> url, ...
    attributes: Mapping[str, str] = field(default_factory=dict)  # raw source tags (category hints etc.)


@dataclass(frozen=True)
class Area:
    slug: str
    name: str
    bbox: BBox
    region: str = "IN"


class Source(ABC):
    """A discovery source. Async because every real source does network I/O."""

    name: str

    @abstractmethod
    def discover(self, area: Area) -> AsyncIterator[RawBusinessRef]:
        """Every business the source knows about inside `area` (bootstrap)."""

    @abstractmethod
    def fetch_changes(self, since: datetime) -> AsyncIterator[RawBusinessRef]:
        """Records created, modified or deleted since `since` (incremental refresh)."""
