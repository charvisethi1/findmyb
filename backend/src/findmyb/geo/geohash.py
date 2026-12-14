"""Minimal geohash encoder + bbox tiling (no external dependency)."""

from __future__ import annotations

from dataclasses import dataclass

_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"


@dataclass(frozen=True)
class BBox:
    south: float
    west: float
    north: float
    east: float

    def __post_init__(self) -> None:
        if not (-90 <= self.south < self.north <= 90 and -180 <= self.west < self.east <= 180):
            raise ValueError(f"invalid bbox {self}")

    def overpass(self) -> str:
        return f"{self.south:.6f},{self.west:.6f},{self.north:.6f},{self.east:.6f}"


def encode(lat: float, lon: float, precision: int = 7) -> str:
    lat_rng, lon_rng = [-90.0, 90.0], [-180.0, 180.0]
    bit, ch, even = 0, 0, True
    out: list[str] = []
    while len(out) < precision:
        rng, val = (lon_rng, lon) if even else (lat_rng, lat)
        mid = (rng[0] + rng[1]) / 2
        if val >= mid:
            ch = (ch << 1) | 1
            rng[0] = mid
        else:
            ch <<= 1
            rng[1] = mid
        even = not even
        bit += 1
        if bit == 5:
            out.append(_BASE32[ch])
            bit, ch = 0, 0
    return "".join(out)


def decode_bbox(gh: str) -> BBox:
    lat_rng, lon_rng = [-90.0, 90.0], [-180.0, 180.0]
    even = True
    for c in gh:
        cd = _BASE32.index(c)
        for mask in (16, 8, 4, 2, 1):
            rng = lon_rng if even else lat_rng
            mid = (rng[0] + rng[1]) / 2
            if cd & mask:
                rng[0] = mid
            else:
                rng[1] = mid
            even = not even
    return BBox(lat_rng[0], lon_rng[0], lat_rng[1], lon_rng[1])


def tiles_for_bbox(bbox: BBox, precision: int = 6) -> list[str]:
    """Geohash cells (at `precision`) that intersect `bbox`, in stable sorted order."""
    sample = decode_bbox(encode(bbox.south, bbox.west, precision))
    dlat, dlon = sample.north - sample.south, sample.east - sample.west
    cells: set[str] = set()
    lat = bbox.south
    while lat < bbox.north + dlat:
        lon = bbox.west
        while lon < bbox.east + dlon:
            cell = decode_bbox(encode(min(lat, bbox.north), min(lon, bbox.east), precision))
            if cell.south < bbox.north and cell.north > bbox.south and cell.west < bbox.east and cell.east > bbox.west:
                cells.add(encode(min(lat, bbox.north), min(lon, bbox.east), precision))
            lon += dlon
        lat += dlat
    return sorted(cells)


def clip(tile: BBox, area: BBox) -> BBox:
    return BBox(
        max(tile.south, area.south), max(tile.west, area.west), min(tile.north, area.north), min(tile.east, area.east)
    )
