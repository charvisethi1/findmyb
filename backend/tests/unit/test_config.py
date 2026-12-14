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
