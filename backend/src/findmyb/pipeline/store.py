"""Persist normalized records. Idempotent: re-storing the same record is a no-op ("unchanged").

Entity resolution across sources (milestone 3) plugs in at `_find_existing_business`.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Literal

from geoalchemy2 import WKTElement
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from findmyb.config import Settings
from findmyb.db.models import Business, BusinessContact, BusinessLocation, BusinessSource, CrawlUrl
from findmyb.pipeline.normalize import NormalizedRecord

Outcome = Literal["new", "updated", "unchanged", "closed", "skipped"]


def url_hash(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()


def _point(rec: NormalizedRecord) -> WKTElement:
    return WKTElement(f"POINT({rec.lon} {rec.lat})", srid=4326)


def _apply_fields(biz: Business, rec: NormalizedRecord) -> None:
    biz.name = rec.name
    biz.name_normalized = rec.name_normalized
    biz.website = rec.website
    biz.domain = rec.domain
    biz.phone_e164 = rec.phones[0] if rec.phones else None
    biz.email = rec.email
    biz.opening_hours = rec.opening_hours
    biz.fields_hash = rec.fields_hash()


def _contacts(rec: NormalizedRecord, business_id: object) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []

    def add(kind: str, value: str, label: str | None = None) -> None:
        rows.append({"business_id": business_id, "kind": kind, "value": value, "label": label,
                     "source": rec.source, "source_url": rec.source_url})  # fmt: skip

    for p in rec.phones:
        add("phone", p)
    if rec.whatsapp:
        add("whatsapp", rec.whatsapp)
    if rec.email:
        add("email", rec.email)
    for net, url in rec.socials.items():
        add("social", url, net)
    return rows


async def _replace_contacts(session: AsyncSession, rec: NormalizedRecord, biz: Business) -> None:
    await session.execute(
        delete(BusinessContact).where(BusinessContact.business_id == biz.id, BusinessContact.source == rec.source)
    )
    rows = _contacts(rec, biz.id)
    if rows:
        await session.execute(insert(BusinessContact).values(rows).on_conflict_do_nothing())


async def _upsert_location(session: AsyncSession, rec: NormalizedRecord, biz: Business) -> None:
    if rec.lat is None or rec.lon is None or rec.geohash is None:
        return
    loc = (
        await session.execute(
            select(BusinessLocation).where(BusinessLocation.business_id == biz.id, BusinessLocation.is_primary)
        )
    ).scalar_one_or_none()
    if loc is None:
        loc = BusinessLocation(business_id=biz.id, is_primary=True)
        session.add(loc)
    loc.geom = _point(rec)
    loc.geohash = rec.geohash
    loc.address = rec.address
    loc.address_text = rec.address_text


async def _register_homepage(session: AsyncSession, settings: Settings, rec: NormalizedRecord, biz: Business) -> None:
    if not rec.website or not rec.domain:
        return
    await session.execute(
        insert(CrawlUrl)
        .values(
            url=rec.website,
            url_hash=url_hash(rec.website),
            domain=rec.domain,
            kind="homepage",
            business_id=biz.id,
            interval_s=settings.refresh_base_interval_site_s,
            next_crawl_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(index_elements=["url_hash"])
    )


async def _find_existing_business(session: AsyncSession, rec: NormalizedRecord) -> Business | None:
    """Entity-resolution hook (milestone 3). For now only exact source identity links records."""
    return None


async def store_record(session: AsyncSession, settings: Settings, rec: NormalizedRecord) -> Outcome:
    now = datetime.now(UTC)
    src = (
        await session.execute(
            select(BusinessSource).where(
                BusinessSource.source == rec.source, BusinessSource.external_id == rec.external_id
            )
        )
    ).scalar_one_or_none()
    new_hash = rec.fields_hash()

    if rec.deleted:
        if src is None or src.business_id is None:
            return "skipped"
        src.deleted_at_source = True
        src.last_seen_at = now
        biz = await session.get(Business, src.business_id)
        if biz and biz.status != "closed":
            biz.status, biz.closed_at, biz.last_changed_at = "closed", now, now
            return "closed"
        return "unchanged"

    if src is not None and src.fields_hash == new_hash and not src.deleted_at_source:
        src.last_seen_at = now
        return "unchanged"

    if src is None:
        biz = await _find_existing_business(session, rec)
        outcome: Outcome = "updated" if biz else "new"
        if biz is None:
            biz = Business(name=rec.name, name_normalized=rec.name_normalized, status="active", first_seen_at=now)
            session.add(biz)
            await session.flush()
        src = BusinessSource(source=rec.source, external_id=rec.external_id, business_id=biz.id)
        session.add(src)
    else:
        outcome = "updated"
        biz_or_none = await session.get(Business, src.business_id) if src.business_id else None
        if biz_or_none is None:
            biz_or_none = Business(name=rec.name, name_normalized=rec.name_normalized, first_seen_at=now)
            session.add(biz_or_none)
            await session.flush()
            src.business_id = biz_or_none.id
        biz = biz_or_none
        if biz.status == "closed":  # reappeared at the source
            biz.status, biz.closed_at = "active", None

    src.source_url = rec.source_url
    src.source_version = rec.version
    src.field_values = rec.field_values()
    src.fields_hash = new_hash
    src.deleted_at_source = False
    src.last_seen_at = now

    _apply_fields(biz, rec)
    biz.last_changed_at = now
    await session.flush()
    await _upsert_location(session, rec, biz)
    await _replace_contacts(session, rec, biz)
    await _register_homepage(session, settings, rec, biz)
    return outcome
