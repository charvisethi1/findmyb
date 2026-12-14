import json
from pathlib import Path

from findmyb.geo.geohash import BBox
from findmyb.sources.osm.overpass import build_query, parse_response
from findmyb.sources.osm.parse import element_to_ref, is_business

FIXTURE = Path(__file__).parents[1] / "fixtures" / "overpass" / "cp_sample.json"


def test_parse_keeps_only_named_active_businesses_and_dedupes() -> None:
    refs = parse_response(json.loads(FIXTURE.read_text()))
    assert sorted(r.external_id for r in refs) == ["node/1001", "way/2002"]


def test_way_uses_center_and_collects_contacts() -> None:
    refs = {r.external_id: r for r in parse_response(json.loads(FIXTURE.read_text()))}
    sb = refs["way/2002"]
    assert (sb.lat, sb.lon) == (28.6322, 77.2190)
    assert sb.phones == ("011 2334 7755; 9811122233",)
    assert sb.socials == {"instagram": "instagram.com/saravanabhavan"}
    assert sb.attributes["cuisine"] == "south_indian"
    assert sb.source_url == "https://www.openstreetmap.org/way/2002"


def test_is_business_rules() -> None:
    assert is_business({"name": "X", "office": "lawyer"})
    assert not is_business({"name": "X", "amenity": "parking"})
    assert not is_business({"name": "X", "shop": "vacant"})
    assert not is_business({"shop": "bakery"})


def test_prefers_english_name() -> None:
    ref = element_to_ref(
        {
            "type": "node",
            "id": 1,
            "lat": 1.0,
            "lon": 2.0,
            "tags": {"name": "बीकानेरवाला", "name:en": "Bikanervala", "shop": "confectionery"},
        }
    )
    assert ref is not None and ref.name == "Bikanervala"


def test_query_includes_bbox_and_business_filters() -> None:
    q = build_query(BBox(28.62, 77.21, 28.64, 77.23))
    assert "(28.620000,77.210000,28.640000,77.230000)" in q
    assert '["shop"]' in q and "restaurant" in q and "out center tags meta" in q
