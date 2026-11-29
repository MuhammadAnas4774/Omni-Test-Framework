"""Base Page Object shared across all Web UI pages."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect

from omni_framework.core.logger import get_logger


class BasePage:
    """Shared navigation, locator, wait, and assertion primitives for Page Objects."""

    path: str = "/"

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.logger = get_logger(f"omni_framework.pages.{self.__class__.__name__}")

    def open(self, query: str = "") -> None:
        """Navigate directly to this page's route."""
        suffix = f"?{query}" if query else ""
        target = f"{self.base_url}{self.path}{suffix}"
        self.logger.info("Navigating to %s", target)
        self.page.goto(target, wait_until="domcontentloaded")

    def by_testid(self, test_id: str) -> Locator:
        """Locate an element cleanly via its `data-testid` attribute."""
        return self.page.get_by_test_id(test_id)

    def fill_testid(self, test_id: str, value: str) -> None:
        """Fill input identified by `data-testid`."""
        self.by_testid(test_id).fill(value)

    def click_testid(self, test_id: str) -> None:
        """Click element identified by `data-testid`."""
        self.by_testid(test_id).click()

    def expect_path(self, expected_path: str) -> None:
        """Assert the browser navigated to `expected_path`."""
        expect(self.page).to_have_url(f"{self.base_url}{expected_path}")

    def tray_count(self) -> int:
        """Read numeric tray count pill from the top navbar."""
        raw = self.by_testid("tray-count").inner_text().strip()
        return int(raw)

    def sign_out(self) -> None:
        """Click the sign-out button in the navigation header."""
        self.click_testid("logout-btn")
