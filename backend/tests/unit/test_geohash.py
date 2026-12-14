import pytest

from findmyb.geo.geohash import BBox, decode_bbox, encode, tiles_for_bbox


def test_encode_known_value() -> None:
    # Reference example from the geohash spec / Wikipedia
    assert encode(57.64911, 10.40744, 11) == "u4pruydqqvj"


def test_decode_contains_point() -> None:
    b = decode_bbox(encode(28.6315, 77.2167, 8))
    assert b.south <= 28.6315 <= b.north and b.west <= 77.2167 <= b.east


def test_tiles_cover_bbox_without_gaps() -> None:
    area = BBox(28.6250, 77.2105, 28.6380, 77.2240)
    tiles = tiles_for_bbox(area, 6)
    assert len(tiles) == len(set(tiles)) and tiles == sorted(tiles)
    for lat in (28.6251, 28.6300, 28.6379):
        for lon in (77.2106, 77.2170, 77.2239):
            assert encode(lat, lon, 6) in tiles


def test_invalid_bbox() -> None:
    with pytest.raises(ValueError, match="invalid bbox"):
        BBox(10, 10, 5, 20)
