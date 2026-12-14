"""SQLAlchemy 2.0 ORM models.

Enum-like columns are plain text guarded by CHECK constraints so new values only
need a one-line migration (see docs/DECISIONS.md, D-007).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geography
from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from findmyb.config import EMBEDDING_DIM

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

BUSINESS_STATUSES = ("active", "closed", "pending_review")
CATEGORY_METHODS = ("rule", "embedding", "llm", "manual")
CONTACT_KINDS = ("phone", "whatsapp", "email", "contact_page", "contact_form", "social")
CRAWL_RUN_TYPES = ("bootstrap", "refresh", "recrawl")
CRAWL_RUN_STATUSES = ("running", "completed", "failed", "cancelled")
URL_KINDS = ("homepage", "about", "contact", "shop", "products", "product", "sitemap", "other")
USER_ROLES = ("consumer", "business_owner", "admin")
CLAIM_STATUSES = ("pending", "approved", "rejected")
INTERACTION_TYPES = (
    "impression",
    "view",
    "dwell",
    "like",
    "save",
    "share",
    "not_interested",
    "contact_click",
    "buy_click",
)


def _in(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# --------------------------------------------------------------------------- taxonomy


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), index=True)
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))

    parent: Mapped[Category | None] = relationship(remote_side=[id])


# --------------------------------------------------------------------------- businesses


class Business(Base):
    __tablename__ = "businesses"
    __table_args__ = (
        CheckConstraint(_in("status", BUSINESS_STATUSES), name="status"),
        CheckConstraint("price_level IS NULL OR price_level BETWEEN 1 AND 4", name="price_level"),
        Index("ix_businesses_status_first_seen", "status", "first_seen_at"),
        # Fuzzy name lookup for entity resolution (pg_trgm).
        Index(
            "ix_businesses_name_trgm",
            "name_normalized",
            postgresql_using="gin",
            postgresql_ops={"name_normalized": "gin_trgm_ops"},
        ),
        # Approximate nearest-neighbour index for semantic search.
        Index(
            "ix_businesses_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    name_normalized: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    website: Mapped[str | None] = mapped_column(Text)
    domain: Mapped[str | None] = mapped_column(String(255), index=True)
    phone_e164: Mapped[str | None] = mapped_column(String(20), index=True)
    email: Mapped[str | None] = mapped_column(String(320))
    opening_hours: Mapped[str | None] = mapped_column(Text)  # OSM opening_hours syntax
    summary: Mapped[str | None] = mapped_column(Text)
    card_description: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default="{}")
    price_level: Mapped[int | None] = mapped_column(SmallInteger)
    has_online_store: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    shop_url: Mapped[str | None] = mapped_column(Text)
    hero_image_url: Mapped[str | None] = mapped_column(Text)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fields_hash: Mapped[str | None] = mapped_column(String(64))
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))
    claimed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    locations: Mapped[list[BusinessLocation]] = relationship(back_populates="business", cascade="all, delete-orphan")
    sources: Mapped[list[BusinessSource]] = relationship(back_populates="business", cascade="all, delete-orphan")
    contacts: Mapped[list[BusinessContact]] = relationship(back_populates="business", cascade="all, delete-orphan")
    categories: Mapped[list[BusinessCategory]] = relationship(back_populates="business", cascade="all, delete-orphan")
    products: Mapped[list[Product]] = relationship(back_populates="business", cascade="all, delete-orphan")


class BusinessLocation(Base):
    __tablename__ = "business_locations"
    __table_args__ = (Index("ix_business_locations_geom", "geom", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    geom: Mapped[Any] = mapped_column(Geography("POINT", srid=4326, spatial_index=False), nullable=False)
    geohash: Mapped[str] = mapped_column(String(12), index=True, nullable=False)
    address_text: Mapped[str | None] = mapped_column(Text)
    address: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    business: Mapped[Business] = relationship(back_populates="locations")


class BusinessSource(Base):
    """One row per (source, external record). `field_values` holds what this source said,
    so every field on `businesses` can be traced back (provenance)."""

    __tablename__ = "business_sources"
    __table_args__ = (UniqueConstraint("source", "external_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    business_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), index=True)
    source: Mapped[str] = mapped_column(String(40), nullable=False)  # osm | website | commoncrawl | places | submission
    external_id: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    raw_payload_key: Mapped[str | None] = mapped_column(Text)  # MinIO object key
    field_values: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    fields_hash: Mapped[str | None] = mapped_column(String(64))
    source_version: Mapped[str | None] = mapped_column(String(64))  # e.g. OSM element version
    deleted_at_source: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    first_seen_at: Mapped[datetime] = _created_at()
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    business: Mapped[Business | None] = relationship(back_populates="sources")


class BusinessContact(Base):
    __tablename__ = "business_contacts"
    __table_args__ = (
        CheckConstraint(_in("kind", CONTACT_KINDS), name="kind"),
        UniqueConstraint("business_id", "kind", "value"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)  # E.164, email, URL ...
    label: Mapped[str | None] = mapped_column(String(100))  # e.g. "instagram"
    source: Mapped[str] = mapped_column(String(40), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)

    business: Mapped[Business] = relationship(back_populates="contacts")


class BusinessCategory(Base):
    __tablename__ = "business_categories"
    __table_args__ = (
        CheckConstraint(_in("method", CATEGORY_METHODS), name="method"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence"),
        Index(
            "uq_business_categories_one_primary",
            "business_id",
            unique=True,
            postgresql_where="is_primary",
        ),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), primary_key=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    reviewed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = _created_at()

    business: Mapped[Business] = relationship(back_populates="categories")
    category: Mapped[Category] = relationship()


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("business_id", "external_key"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    external_key: Mapped[str] = mapped_column(String(500), nullable=False)  # sku / url / name hash
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    url: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(Text)
    availability: Mapped[str | None] = mapped_column(String(40))
    source_url: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    business: Mapped[Business] = relationship(back_populates="products")


# --------------------------------------------------------------------------- crawling


class CrawlRun(Base):
    __tablename__ = "crawl_runs"
    __table_args__ = (
        CheckConstraint(_in("type", CRAWL_RUN_TYPES), name="type"),
        CheckConstraint(_in("status", CRAWL_RUN_STATUSES), name="status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    area: Mapped[str | None] = mapped_column(Text)
    workflow_id: Mapped[str | None] = mapped_column(String(200))
    checkpoint: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    stats: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    diff_report: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = _created_at()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CrawlUrl(Base):
    __tablename__ = "crawl_urls"
    __table_args__ = (
        CheckConstraint(_in("kind", URL_KINDS), name="kind"),
        Index("ix_crawl_urls_due", "next_crawl_at", "priority"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    url_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="other")
    business_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("businesses.id", ondelete="SET NULL"), index=True)
    etag: Mapped[str | None] = mapped_column(Text)
    last_modified: Mapped[str | None] = mapped_column(Text)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    fields_hash: Mapped[str | None] = mapped_column(String(64))
    last_status: Mapped[int | None] = mapped_column(SmallInteger)
    consecutive_failures: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    last_crawled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_crawl_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    interval_s: Mapped[int] = mapped_column(Integer, nullable=False)
    change_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    priority: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    created_at: Mapped[datetime] = _created_at()


class SourceState(Base):
    """Small key/value store for per-source cursors, e.g. the OSM replication sequence."""

    __tablename__ = "source_state"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


# --------------------------------------------------------------------------- users


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint(_in("role", USER_ROLES), name="role"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    device_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    email: Mapped[str | None] = mapped_column(String(320), unique=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="consumer")
    created_at: Mapped[datetime] = _created_at()


class BusinessClaim(Base):
    __tablename__ = "business_claims"
    __table_args__ = (CheckConstraint(_in("status", CLAIM_STATUSES), name="status"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    created_at: Mapped[datetime] = _created_at()
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserInteraction(Base):
    __tablename__ = "user_interactions"
    __table_args__ = (
        CheckConstraint(_in("type", INTERACTION_TYPES), name="type"),
        Index("ix_user_interactions_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    dwell_ms: Mapped[int | None] = mapped_column(Integer)
    extra: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    created_at: Mapped[datetime] = _created_at()
