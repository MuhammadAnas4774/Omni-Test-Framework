"""Unit tests validating Excel, SQLite/DB, Redis providers, and multi-domain extensibility."""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from data.seed_all import seed_excel, seed_redis, seed_sqlite
from omni_framework.core.config import FrameworkConfig
from omni_framework.core.data import (
    DatabaseDataProvider,
    ExcelDataProvider,
    RedisDataProvider,
    TestDataManager,
)
from omni_framework.core.domain_registry import DomainAdapter, DomainRegistry, build_default_registry


class MockApiDomainAdapter(DomainAdapter):
    """Demonstrates registering a future API testing domain alongside Web UI."""

    domain_name = "api"

    def setup(self, config: FrameworkConfig) -> dict[str, str]:
        return {"base_url": config.base_url}

    def teardown(self, runtime: dict[str, str]) -> None:
        runtime.clear()


@pytest.mark.unit
@allure.feature("Core Data Providers")
@allure.story("Excel, Database, and Redis adapters")
def test_all_data_providers_roundtrip(tmp_path: Path) -> None:
    excel_file = seed_excel(tmp_path / "data.xlsx")
    db_file = seed_sqlite(tmp_path / "test.db")

    excel = ExcelDataProvider(excel_file)
    db = DatabaseDataProvider(db_file)
    redis_prov = RedisDataProvider(mode="embedded")

    manager = TestDataManager()
    manager.register(excel)
    manager.register(db)
    manager.register(redis_prov)
    seed_redis(redis_prov)

    try:
        assert manager.list_providers() == ["db", "excel", "redis"]

        student = manager.get_case("excel", "login_users", "valid_student")
        assert student["email"] == "student@kitdesk.edu"

        db_rows = manager.get_records("db", "checkout_cases", filters={"pickup_method": "locker"})
        assert len(db_rows) == 1
        assert db_rows[0]["case_id"] == "valid_locker_checkout"

        manager.write_record(
            "redis",
            "session_profiles",
            {"case_id": "temp_profile", "note": "unit_check"},
        )
        fetched = manager.get_case("redis", "session_profiles", "temp_profile")
        assert fetched["note"] == "unit_check"
    finally:
        manager.close_all()


@pytest.mark.unit
@allure.feature("Core Extensibility")
@allure.story("DomainRegistry multi-domain plugin support")
def test_domain_registry_supports_future_domains() -> None:
    registry: DomainRegistry = build_default_registry()
    assert registry.list_domains() == ["web"]

    registry.register(MockApiDomainAdapter())
    assert registry.list_domains() == ["api", "web"]

    cfg = FrameworkConfig.from_env()
    runtime = registry.get("api").setup(cfg)
    assert runtime["base_url"] == cfg.base_url
    registry.get("api").teardown(runtime)
