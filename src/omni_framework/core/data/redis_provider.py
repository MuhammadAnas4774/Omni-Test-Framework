"""Redis test-data provider supporting live Redis and embedded FakeRedis fallback."""

from __future__ import annotations

import json
from typing import Any

import fakeredis
import redis

from omni_framework.core.data.base import DataProvider, matches_filters
from omni_framework.core.logger import get_logger

logger = get_logger("omni_framework.data.redis")


class RedisDataProvider(DataProvider):
    """Stores and retrieves JSON test-data payloads keyed as `<source>:<key>` in Redis."""

    provider_name = "redis"

    def __init__(self, redis_url: str = "redis://127.0.0.1:6379/0", mode: str = "auto") -> None:
        self.redis_url = redis_url
        self.mode = mode
        self.backend_mode = "uninitialized"
        self._client: redis.Redis | None = None

    def connect(self) -> None:
        """Connect to live Redis when reachable, or embedded FakeRedis in auto/embedded mode."""
        if self._client is not None:
            return

        if self.mode != "embedded":
            try:
                client = redis.Redis.from_url(self.redis_url, decode_responses=True, socket_timeout=1.5)
                client.ping()
                self._client = client
                self.backend_mode = "live"
                logger.info("Connected RedisDataProvider to live Redis (%s)", self.redis_url)
                return
            except Exception as exc:
                if self.mode == "live":
                    raise RuntimeError(f"Live Redis required but unreachable at {self.redis_url}: {exc}") from exc
                logger.info("Live Redis unavailable (%s); using embedded FakeRedis", exc)

        self._client = fakeredis.FakeRedis(decode_responses=True)
        self.backend_mode = "fakeredis"
        logger.info("Connected RedisDataProvider using embedded FakeRedis")

    def _ensure_client(self) -> redis.Redis:
        if self._client is None:
            self.connect()
        assert self._client is not None
        return self._client

    def get_records(
        self,
        source: str,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """List all JSON records stored under namespace `<source>:*`."""
        client = self._ensure_client()
        keys = sorted(client.keys(f"{source}:*"))
        results: list[dict[str, Any]] = []
        for full_key in keys:
            raw = client.get(full_key)
            if not raw:
                continue
            payload = json.loads(raw)
            if isinstance(payload, dict) and matches_filters(payload, filters):
                results.append(payload)
        return results

    def get_record_by_key(
        self,
        source: str,
        key: str,
        key_field: str = "case_id",
    ) -> dict[str, Any]:
        """Fetch one JSON record directly by `<source>:<key>`, or scan namespace by `key_field`."""
        client = self._ensure_client()
        direct = client.get(f"{source}:{key}")
        if direct:
            return json.loads(direct)

        for row in self.get_records(source):
            if str(row.get(key_field, "")).strip() == str(key).strip():
                return row
        raise KeyError(f"Key '{key}' not found in Redis namespace '{source}'")

    def write_record(self, source: str, record: dict[str, Any]) -> None:
        """Store JSON payload under `<source>:<case_id>` (or `<source>:<key>`)."""
        client = self._ensure_client()
        record_key = record.get("case_id") or record.get("key") or record.get("id")
        if not record_key:
            raise ValueError("Redis record requires 'case_id', 'key', or 'id' field.")
        client.set(f"{source}:{record_key}", json.dumps(record))

    def seed_namespace(self, source: str, records: list[dict[str, Any]]) -> None:
        """Bulk-populate Redis keys for a test namespace."""
        for rec in records:
            self.write_record(source, rec)

    def close(self) -> None:
        """Close Redis client handle if open."""
        if self._client is not None:
            self._client.close()
            self._client = None
