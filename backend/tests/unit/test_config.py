import pytest

from findmyb.config import Settings


def test_target_regions_parsed_from_comma_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TARGET_REGIONS", "in, lk ,")
    assert Settings(_env_file=None).target_regions == ["IN", "LK"]  # type: ignore[call-arg]


def test_defaults_are_polite() -> None:
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.crawler_rate_per_domain <= 1.0
    assert "+http" in s.crawler_user_agent  # UA carries a contact URL
    assert s.refresh_min_interval_s <= s.refresh_base_interval_site_s <= s.refresh_max_interval_s
    assert s.llm_provider == "none"


def test_dev_secrets_rejected_outside_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "prod")
    with pytest.raises(ValueError, match="admin_password"):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_render_style_values_are_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@dpg-x-a:5432/db")
    monkeypatch.setenv("MEILI_URL", "meilisearch-abc")
    monkeypatch.setenv("S3_ENDPOINT_URL", "objectstore-abc:9000")
    monkeypatch.setenv("TEMPORAL_ADDRESS", "temporal-abc")
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.database_url == "postgresql+asyncpg://u:p@dpg-x-a:5432/db"
    assert s.meili_url == "http://meilisearch-abc:7700"
    assert s.s3_endpoint_url == "http://objectstore-abc:9000"
    assert s.temporal_address == "temporal-abc:7233"


def _free_tier_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Supabase Postgres only: every optional service switched off, as in docs/DEPLOY-FREE.md."""
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("ADMIN_PASSWORD", "a-real-password")
    for key in ("REDIS_URL", "MEILI_URL", "S3_ENDPOINT_URL", "TEMPORAL_ADDRESS"):
        monkeypatch.setenv(key, "")


def test_switched_off_services_need_no_secrets_in_prod(monkeypatch: pytest.MonkeyPatch) -> None:
    _free_tier_env(monkeypatch)
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert not any(s.enabled(name) for name in ("redis", "meilisearch", "objectstore", "temporal"))


def test_switched_on_service_still_needs_its_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    _free_tier_env(monkeypatch)
    monkeypatch.setenv("MEILI_URL", "https://search.example")
    with pytest.raises(ValueError, match="meili_master_key"):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_admin_password_still_required_when_services_are_off(monkeypatch: pytest.MonkeyPatch) -> None:
    _free_tier_env(monkeypatch)
    monkeypatch.delenv("ADMIN_PASSWORD")
    with pytest.raises(ValueError, match="admin_password"):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_supabase_style_url_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://postgres.abc:pw@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?sslmode=require",
    )
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.database_url == (
        "postgresql+asyncpg://postgres.abc:pw@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?ssl=require"
    )
