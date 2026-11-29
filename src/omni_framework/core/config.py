"""Centralized runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class FrameworkConfig:
    """Immutable configuration object shared across domains, data providers, and reporters."""

    browser: str
    headless: bool
    base_url: str
    timeout_ms: int
    slow_mo_ms: int
    excel_path: Path
    db_path: Path
    db_url: str
    redis_url: str
    redis_mode: str
    allure_results_dir: Path
    screenshots_dir: Path
    traces_dir: Path

    @classmethod
    def from_env(cls) -> "FrameworkConfig":
        """Build configuration from environment variables with local defaults."""
        headless_raw = os.environ.get("OMNI_HEADLESS", "true").strip().lower()
        headless = headless_raw not in {"0", "false", "no", "off"}

        return cls(
            browser=os.environ.get("OMNI_BROWSER", "chromium").strip().lower(),
            headless=headless,
            base_url=os.environ.get("OMNI_BASE_URL", "http://127.0.0.1:8765").rstrip("/"),
            timeout_ms=int(os.environ.get("OMNI_TIMEOUT_MS", "10000")),
            slow_mo_ms=int(os.environ.get("OMNI_SLOW_MO_MS", "0")),
            excel_path=Path(os.environ.get("OMNI_EXCEL_PATH", str(ROOT_DIR / "data" / "test_data.xlsx"))),
            db_path=Path(os.environ.get("OMNI_DB_PATH", str(ROOT_DIR / "data" / "omni_test.db"))),
            db_url=os.environ.get("OMNI_DB_URL", "").strip(),
            redis_url=os.environ.get("OMNI_REDIS_URL", "redis://127.0.0.1:6379/0").strip(),
            redis_mode=os.environ.get("OMNI_REDIS_MODE", "auto").strip().lower(),
            allure_results_dir=Path(
                os.environ.get("OMNI_ALLURE_DIR", str(ROOT_DIR / "reports" / "allure-results"))
            ),
            screenshots_dir=Path(
                os.environ.get("OMNI_SCREENSHOT_DIR", str(ROOT_DIR / "reports" / "screenshots"))
            ),
            traces_dir=Path(
                os.environ.get("OMNI_TRACES_DIR", str(ROOT_DIR / "reports" / "traces"))
            ),
        )
