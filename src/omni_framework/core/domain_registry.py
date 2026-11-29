"""Extensible domain registry supporting Web UI today and future test domains (API, Mobile)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from omni_framework.core.config import FrameworkConfig


class DomainAdapter(ABC):
    """Contract that every automation domain (web, api, mobile) implements."""

    domain_name: str

    @abstractmethod
    def setup(self, config: FrameworkConfig) -> Any:
        """Initialize domain runtime resources and return a context object."""

    @abstractmethod
    def teardown(self, runtime: Any) -> None:
        """Cleanly dispose domain runtime resources."""


class WebDomainAdapter(DomainAdapter):
    """Web UI domain adapter backed by Playwright cross-browser sessions."""

    domain_name = "web"

    def setup(self, config: FrameworkConfig) -> dict[str, Any]:
        from omni_framework.core.browser_factory import BrowserFactory

        factory = BrowserFactory(config)
        return {"factory": factory}

    def teardown(self, runtime: Any) -> None:
        factory = runtime.get("factory") if isinstance(runtime, dict) else None
        if factory is not None:
            factory.stop()


class DomainRegistry:
    """Registry allowing new automation domains to plug into the shared framework core."""

    def __init__(self) -> None:
        self._adapters: dict[str, DomainAdapter] = {}

    def register(self, adapter: DomainAdapter) -> None:
        """Register or replace a domain adapter by its unique domain_name."""
        self._adapters[adapter.domain_name] = adapter

    def get(self, domain_name: str) -> DomainAdapter:
        """Fetch a registered adapter or raise a descriptive KeyError."""
        if domain_name not in self._adapters:
            registered = ", ".join(sorted(self._adapters)) or "none"
            raise KeyError(f"Unknown automation domain '{domain_name}'. Registered: {registered}")
        return self._adapters[domain_name]

    def list_domains(self) -> list[str]:
        """Return sorted names of registered domains."""
        return sorted(self._adapters)


def build_default_registry() -> DomainRegistry:
    """Create the default framework registry pre-loaded with the Web UI domain."""
    registry = DomainRegistry()
    registry.register(WebDomainAdapter())
    return registry
