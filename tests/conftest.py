"""Pytest configuration, live KitDesk server fixture, Playwright POM wiring, and Allure hooks."""

from __future__ import annotations

import os
import socket
import threading
import time
from pathlib import Path
from typing import Any, Generator

import pytest
import requests
import uvicorn
from playwright.sync_api import Page

from data.seed_all import seed_excel, seed_redis, seed_sqlite
from omni_framework.core.config import FrameworkConfig
from omni_framework.core.data import (
    DatabaseDataProvider,
    ExcelDataProvider,
    RedisDataProvider,
    TestDataManager,
)
from omni_framework.core.domain_registry import DomainRegistry, build_default_registry
from omni_framework.core.logger import ScenarioLogCapture, get_logger
from omni_framework.core.reporting import (
    attach_json,
    attach_screenshot,
    attach_text,
    write_environment_properties,
)
from omni_framework.domains.web.pages import (
    CatalogPage,
    CheckoutPage,
    LoginPage,
    OrdersPage,
    RequestPage,
)

logger = get_logger("omni_framework.tests")


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_server(base_url: str, timeout_s: float = 15.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            resp = requests.get(f"{base_url}/api/health", timeout=1.0)
            if resp.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.2)
    raise RuntimeError(f"KitDesk server did not become healthy at {base_url} within {timeout_s}s")


@pytest.fixture(scope="session")
def base_url() -> Generator[str, None, None]:
    """Ensure KitDesk is running locally (unless OMNI_EXTERNAL_URL is set) and yield its URL."""
    external = os.environ.get("OMNI_EXTERNAL_URL", "").strip().rstrip("/")
    if external:
        _wait_for_server(external)
        yield external
        return

    port = _find_free_port()
    url = f"http://127.0.0.1:{port}"
    os.environ["OMNI_BASE_URL"] = url

    from app.main import app as kitdesk_app

    config = uvicorn.Config(kitdesk_app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        _wait_for_server(url)
        logger.info("Started embedded KitDesk server at %s", url)
        yield url
    finally:
        server.should_exit = True
        thread.join(timeout=5)


@pytest.fixture(scope="session")
def framework_config(base_url: str) -> FrameworkConfig:
    """Build session-wide FrameworkConfig bound to the active server URL."""
    os.environ["OMNI_BASE_URL"] = base_url
    return FrameworkConfig.from_env()


@pytest.fixture(scope="session")
def data_manager(framework_config: FrameworkConfig) -> Generator[TestDataManager, None, None]:
    """Seed and register Excel, SQLite/PostgreSQL, and Redis data providers."""
    seed_excel(framework_config.excel_path)
    seed_sqlite(framework_config.db_path)

    excel_prov = ExcelDataProvider(framework_config.excel_path)
    db_prov = DatabaseDataProvider(framework_config.db_path, db_url=framework_config.db_url)
    redis_prov = RedisDataProvider(framework_config.redis_url, mode=framework_config.redis_mode)

    manager = TestDataManager()
    manager.register(excel_prov)
    manager.register(db_prov)
    manager.register(redis_prov)
    seed_redis(redis_prov)

    write_environment_properties(
        framework_config,
        redis_backend=redis_prov.backend_mode,
        db_backend=db_prov.backend_mode,
    )
    try:
        yield manager
    finally:
        manager.close_all()


@pytest.fixture(scope="session")
def domain_registry() -> DomainRegistry:
    """Provide the multi-domain registry configured for Web UI."""
    return build_default_registry()


@pytest.fixture(scope="session")
def web_runtime(
    domain_registry: DomainRegistry,
    framework_config: FrameworkConfig,
) -> Generator[dict[str, Any], None, None]:
    """Start the Web UI domain adapter (Playwright browser) once per session."""
    adapter = domain_registry.get("web")
    runtime = adapter.setup(framework_config)
    try:
        yield runtime
    finally:
        adapter.teardown(runtime)


@pytest.fixture
def scenario_context() -> dict[str, Any]:
    """Per-scenario mutable state dictionary shared across BDD steps."""
    return {}


@pytest.fixture
def web_page(
    request: pytest.FixtureRequest,
    web_runtime: dict[str, Any],
    framework_config: FrameworkConfig,
    base_url: str,
) -> Generator[Page, None, None]:
    """Provide an isolated Playwright page, clean app state, log capture, and Allure artifacts."""
    requests.post(f"{base_url}/api/reset", timeout=5).raise_for_status()

    factory = web_runtime["factory"]
    context, page = factory.new_context_and_page()
    log_capture = ScenarioLogCapture()

    with log_capture.capture():
        yield page

    rep_call = getattr(request.node, "rep_call", None)
    failed = bool(rep_call and rep_call.failed)
    capture_evidence = os.environ.get("OMNI_CAPTURE_EVIDENCE", "true").lower() in {
        "1",
        "true",
        "yes",
    }

    if failed:
        attach_screenshot(
            page,
            name=f"FAIL_{request.node.name}",
            out_dir=framework_config.screenshots_dir,
        )
    elif capture_evidence:
        attach_screenshot(
            page,
            name=f"EVIDENCE_{request.node.name}",
            out_dir=framework_config.screenshots_dir,
        )

    captured_logs = log_capture.read_text()
    if captured_logs:
        attach_text(captured_logs, name=f"logs_{request.node.name}")

    context.close()


@pytest.fixture
def pages(web_page: Page, base_url: str) -> dict[str, Any]:
    """Construct Page Object Model instances bound to the current test page."""
    return {
        "login": LoginPage(web_page, base_url),
        "catalog": CatalogPage(web_page, base_url),
        "checkout": CheckoutPage(web_page, base_url),
        "request": RequestPage(web_page, base_url),
        "orders": OrdersPage(web_page, base_url),
        "raw": web_page,
    }


@pytest.fixture
def attach_case_data():
    """Expose Allure JSON attachment helper to BDD steps."""
    return attach_json


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):
    """Store call phase outcome on the pytest node so fixtures can detect test failures."""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)
