"""Abstract DataProvider contract and centralized TestDataManager registry."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from omni_framework.core.logger import get_logger

logger = get_logger("omni_framework.data")


class DataProvider(ABC):
    """Unified interface implemented by Excel, Database, and Redis data providers."""

    provider_name: str

    @abstractmethod
    def connect(self) -> None:
        """Open connection or validate backing data store."""

    @abstractmethod
    def get_records(
        self,
        source: str,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch records from a sheet, table, or key namespace with optional equality filters."""

    @abstractmethod
    def get_record_by_key(
        self,
        source: str,
        key: str,
        key_field: str = "case_id",
    ) -> dict[str, Any]:
        """Fetch a single record matching the specified identifier."""

    @abstractmethod
    def write_record(self, source: str, record: dict[str, Any]) -> None:
        """Persist or cache a record into the target store."""

    @abstractmethod
    def close(self) -> None:
        """Release underlying connection handles."""


def matches_filters(record: dict[str, Any], filters: dict[str, Any] | None) -> bool:
    """Return True when all key-value pairs in filters match the record."""
    if not filters:
        return True
    for k, expected in filters.items():
        if str(record.get(k, "")).strip() != str(expected).strip():
            return False
    return True


class TestDataManager:
    """Facade routing test-data lookups across registered providers."""

    __test__ = False

    def __init__(self) -> None:
        self._providers: dict[str, DataProvider] = {}

    def register(self, provider: DataProvider, auto_connect: bool = True) -> None:
        """Register a provider instance under its provider_name."""
        if auto_connect:
            provider.connect()
        self._providers[provider.provider_name] = provider
        logger.info("Registered data provider '%s'", provider.provider_name)

    def provider(self, name: str) -> DataProvider:
        """Return a registered provider by name."""
        if name not in self._providers:
            available = ", ".join(sorted(self._providers)) or "none"
            raise KeyError(f"Data provider '{name}' is not registered. Available: {available}")
        return self._providers[name]

    def list_providers(self) -> list[str]:
        """Return sorted registered provider names."""
        return sorted(self._providers)

    def get_records(
        self,
        provider_name: str,
        source: str,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch multiple rows from the named provider."""
        rows = self.provider(provider_name).get_records(source, filters=filters)
        logger.info(
            "Fetched %d record(s) from %s:%s filters=%s",
            len(rows),
            provider_name,
            source,
            filters or {},
        )
        return rows

    def get_case(
        self,
        provider_name: str,
        source: str,
        case_id: str,
        key_field: str = "case_id",
    ) -> dict[str, Any]:
        """Fetch one named test-data case from any provider."""
        row = self.provider(provider_name).get_record_by_key(source, case_id, key_field=key_field)
        logger.info("Loaded case '%s' from %s:%s", case_id, provider_name, source)
        return row

    def write_record(self, provider_name: str, source: str, record: dict[str, Any]) -> None:
        """Write or cache a record using the specified provider."""
        self.provider(provider_name).write_record(source, record)

    def close_all(self) -> None:
        """Close every registered provider safely."""
        for prov in self._providers.values():
            prov.close()
