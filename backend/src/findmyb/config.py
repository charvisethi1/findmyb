"""Application settings, loaded only from environment variables / `.env`."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Dev-only defaults. Settings refuses to load them when ENV != "dev".
_DEV_SECRETS = {
    "meili_master_key": "dev-master-key-change-me",
    "s3_secret_key": "findmyb-secret",
    "admin_password": "change-me",
}

# Optional services and the setting that switches each one on.
_SERVICE_SETTING = {
    "redis": "redis_url",
    "meilisearch": "meili_url",
    "objectstore": "s3_endpoint_url",
    "temporal": "temporal_address",
}
# Dev secrets that belong to an optional service.
_SECRET_OWNER = {"meili_master_key": "meilisearch", "s3_secret_key": "objectstore"}

# Embedding vector size is fixed at migration time (see docs/DECISIONS.md, D-004).
EMBEDDING_DIM = 384


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: str = "dev"
    log_level: str = "INFO"

    # --- Storage -------------------------------------------------------------
    # REDIS_URL, MEILI_URL, S3_ENDPOINT_URL and TEMPORAL_ADDRESS may be set to "" to switch that
    # service off (free-tier deploys, docs/DEPLOY-FREE.md). The API then starts and /health skips it.
    database_url: str = "postgresql+asyncpg://findmyb:findmyb@localhost:5432/findmyb"
    redis_url: str = "redis://localhost:6379/0"
    meili_url: str = "http://localhost:7700"
    meili_master_key: str = _DEV_SECRETS["meili_master_key"]
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "findmyb"
    s3_secret_key: str = _DEV_SECRETS["s3_secret_key"]
    s3_bucket_snapshots: str = "snapshots"
    snapshot_retention: int = 3

    # --- Orchestration -------------------------------------------------------
    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "findmyb-crawl"

    # --- Region --------------------------------------------------------------
    target_regions: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["IN"])
    default_area: str = "Connaught Place, Delhi"
    # Repo-level data/ (taxonomy, areas, seed). In containers it is mounted at /data.
    data_dir: Path = Path(__file__).resolve().parents[3] / "data"

    # --- Official APIs (usage policies apply instead of robots.txt, D-012) ---
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    nominatim_url: str = "https://nominatim.openstreetmap.org"

    # --- Crawling politeness -------------------------------------------------
    crawler_user_agent: str = "FindMyBBot/0.1 (+http://localhost:3000/bot)"
    crawler_rate_per_domain: float = 1.0  # requests per second per domain
    crawler_max_retries: int = 4
    crawler_timeout_s: float = 20.0
    crawler_max_bytes: int = 5_000_000

    # --- Adaptive refresh (D-006) --------------------------------------------
    refresh_base_interval_site_s: int = 7 * 86400
    refresh_base_interval_osm_s: int = 86400
    refresh_min_interval_s: int = 86400
    refresh_max_interval_s: int = 30 * 86400
    refresh_shrink_factor: float = 0.5
    refresh_grow_factor: float = 1.5
    refresh_shop_priority_boost: float = 2.0
    refresh_change_rate_alpha: float = 0.3

    # --- Feature flags -------------------------------------------------------
    enable_common_crawl: bool = False
    enable_places_api: bool = False
    llm_provider: str = "none"  # none | anthropic | openai | ollama | fake (D-002)
    llm_model: str = ""

    # --- Admin ---------------------------------------------------------------
    admin_user: str = "admin"
    admin_password: str = _DEV_SECRETS["admin_password"]

    @field_validator("target_regions", mode="before")
    @classmethod
    def _split_regions(cls, v: object) -> object:
        if isinstance(v, str):
            return [r.strip().upper() for r in v.split(",") if r.strip()]
        return v

    @field_validator("database_url", mode="before")
    @classmethod
    def _asyncpg_driver(cls, v: object) -> object:
        # Hosts like Render and Supabase hand out postgres:// or postgresql:// URLs; we need the asyncpg
        # driver. asyncpg takes `ssl=` rather than libpq's `sslmode=`, so translate that query param too.
        if isinstance(v, str):
            for prefix in ("postgres://", "postgresql://"):
                if v.startswith(prefix):
                    v = "postgresql+asyncpg://" + v.removeprefix(prefix)
                    break
            if v.startswith("postgresql+asyncpg://"):
                v = re.sub(r"([?&])sslmode=", r"\1ssl=", v)
        return v

    @field_validator("meili_url", "s3_endpoint_url", mode="before")
    @classmethod
    def _http_service_url(cls, v: object, info: ValidationInfo) -> object:
        # Accept a bare private-network host ("meilisearch-abc") and add scheme + default port.
        if isinstance(v, str) and v and "://" not in v:
            port = {"meili_url": 7700, "s3_endpoint_url": 9000}[str(info.field_name)]
            return f"http://{v}" if ":" in v else f"http://{v}:{port}"
        return v

    @field_validator("temporal_address", mode="before")
    @classmethod
    def _temporal_port(cls, v: object) -> object:
        return f"{v}:7233" if isinstance(v, str) and v and ":" not in v else v

    def enabled(self, service: str) -> bool:
        """Whether an optional backing service is configured ("" switches it off)."""
        return bool(getattr(self, _SERVICE_SETTING[service]))

    @model_validator(mode="after")
    def _no_dev_secrets_outside_dev(self) -> Settings:
        if self.env != "dev":
            # A secret only matters when the service that uses it is switched on.
            owner = _SECRET_OWNER
            active = {k: v for k, v in _DEV_SECRETS.items() if k not in owner or self.enabled(owner[k])}
            leaked = [k for k, v in active.items() if getattr(self, k) == v or "change-me" in getattr(self, k)]
            if leaked:
                raise ValueError(f"set real values for {leaked} in .env when ENV={self.env}")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
