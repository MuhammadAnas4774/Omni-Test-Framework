"""Allure attachment helpers and environment metadata writer."""

from __future__ import annotations

import json
import platform
from pathlib import Path
from typing import Any

import allure
from playwright.sync_api import Page

from omni_framework.core.config import FrameworkConfig


def write_environment_properties(
    config: FrameworkConfig,
    redis_backend: str,
    db_backend: str,
) -> None:
    """Write Allure environment.properties so the report displays runtime metadata."""
    config.allure_results_dir.mkdir(parents=True, exist_ok=True)
    env_file = config.allure_results_dir / "environment.properties"
    lines = [
        f"Browser={config.browser}",
        f"Headless={config.headless}",
        f"BaseURL={config.base_url}",
        f"OS={platform.system()} {platform.release()}",
        f"Python={platform.python_version()}",
        f"DatabaseProvider={db_backend}",
        f"RedisProvider={redis_backend}",
        "Project=Omni-Test-Framework (KitDesk Web UI)",
    ]
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def attach_screenshot(page: Page, name: str, out_dir: Path | None = None) -> bytes:
    """Capture a full-page PNG screenshot, optionally save to disk, and attach to Allure."""
    png_bytes = page.screenshot(full_page=True)
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        safe = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in name)
        (out_dir / f"{safe}.png").write_bytes(png_bytes)
    allure.attach(png_bytes, name=name, attachment_type=allure.attachment_type.PNG)
    return png_bytes


def attach_text(content: str, name: str) -> None:
    """Attach plain text (such as captured execution logs) to Allure."""
    if content:
        allure.attach(content, name=name, attachment_type=allure.attachment_type.TEXT)


def attach_json(payload: Any, name: str) -> None:
    """Attach formatted JSON test-data context to Allure."""
    allure.attach(
        json.dumps(payload, indent=2, default=str),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )
