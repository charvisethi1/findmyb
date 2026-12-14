import pytest

from findmyb.normalize.name import clean_name, normalize_name
from findmyb.normalize.phone import parse_phones, to_e164
from findmyb.normalize.url import canonicalize_url, registrable_domain
from findmyb.pipeline.normalize import normalize_ref
from findmyb.sources.base import RawBusinessRef


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+91 11 2332 4403", "+911123324403"),
        ("011 2334 7755", "+911123347755"),
        ("98111 22233", "+919811122233"),
        ("12345", None),
        ("", None),
    ],
)
def test_to_e164(raw: str, expected: str | None) -> None:
    assert to_e164(raw) == expected


def test_parse_phones_splits_and_dedupes() -> None:
    assert parse_phones("011 2334 7755; 9811122233, +91 98111 22233") == ["+911123347755", "+919811122233"]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("wengers.in", "https://wengers.in/"),
        ("HTTP://WWW.Example.COM:80/a?utm_source=x&b=2#frag", "http://www.example.com/a?b=2"),
        ("https://shop.example.in/p?gclid=1&id=9", "https://shop.example.in/p?id=9"),
        ("not a url", None),
        ("mailto:x@y.z", None),
        ("localhost", None),
        ("tel:+911123324403", None),
        ("javascript:void(0)", None),
        ("shop.in:8080/x", "https://shop.in:8080/x"),
        ("https://user:pw@evil.in/", None),
    ],
)
def test_canonicalize_url(raw: str, expected: str | None) -> None:
    assert canonicalize_url(raw) == expected


def test_registrable_domain() -> None:
    assert registrable_domain("https://www.Wengers.in/about") == "wengers.in"


def test_names() -> None:
    assert clean_name("  Wenger's   Bakery ") == "Wenger's Bakery"
    assert normalize_name("Haldiram's Pvt. Ltd.") == "haldiram s"
    assert normalize_name("Khan Chacha & Sons Private Limited") == "khan chacha and sons"


def test_normalize_ref_end_to_end() -> None:
    ref = RawBusinessRef(
        source="osm", external_id="way/2002", name=" Saravana  Bhavan ", lat=28.6322, lon=77.219,
        website="https://www.facebook.com/saravanabhavan", phones=("011 2334 7755; 9811122233",),
        email="MAILTO:Info@SB.in", address={"street": "P Block", "city": "New Delhi", "postcode": "110001"},
    )  # fmt: skip
    rec = normalize_ref(ref)
    assert rec.name == "Saravana Bhavan"
    assert rec.website is None  # Facebook is not the business's own website
    assert rec.phones == ("+911123347755", "+919811122233")
    assert rec.email == "info@sb.in"
    assert rec.address_text == "P Block, New Delhi, 110001"
    assert rec.geohash is not None and rec.geohash.startswith("ttnf")
    assert rec.fields_hash() == normalize_ref(ref).fields_hash()  # deterministic
