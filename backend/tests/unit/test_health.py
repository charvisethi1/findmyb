import pytest

from findmyb import health
from findmyb.config import Settings


async def test_switched_off_services_report_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("REDIS_URL", "MEILI_URL", "S3_ENDPOINT_URL", "TEMPORAL_ADDRESS"):
        monkeypatch.setenv(key, "")
    called: list[str] = []

    async def fake_postgres(_: Settings) -> None:
        called.append("postgres")

    monkeypatch.setitem(health.PROBES, "postgres", fake_postgres)
    checks = await health.check_all(Settings(_env_file=None))  # type: ignore[call-arg]
    assert checks == {
        "postgres": "ok",
        "redis": health.DISABLED,
        "meilisearch": health.DISABLED,
        "objectstore": health.DISABLED,
        "temporal": health.DISABLED,
    }
    assert called == ["postgres"]


async def test_switched_on_service_is_still_probed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MEILI_URL", "")

    async def boom(_: Settings) -> None:
        raise ConnectionError("down")

    for name in health.PROBES:
        monkeypatch.setitem(health.PROBES, name, boom)
    checks = await health.check_all(Settings(_env_file=None))  # type: ignore[call-arg]
    assert checks["meilisearch"] == health.DISABLED
    assert checks["redis"].startswith("error: ConnectionError")
