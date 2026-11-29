"""Cross-browser Playwright lifecycle manager."""

from __future__ import annotations

from typing import Literal

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from omni_framework.core.config import FrameworkConfig
from omni_framework.core.logger import get_logger

BrowserName = Literal["chromium", "firefox", "webkit", "chrome", "msedge"]
logger = get_logger("omni_framework.browser")

SUPPORTED_BROWSERS = {"chromium", "firefox", "webkit", "chrome", "msedge"}


class BrowserFactory:
    """Starts and tears down Playwright browsers and isolated per-test contexts."""

    def __init__(self, config: FrameworkConfig) -> None:
        self.config = config
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    def start(self) -> Browser:
        """Start Playwright and launch the configured browser engine."""
        if self._browser is not None:
            return self._browser

        browser_name = self.config.browser
        if browser_name not in SUPPORTED_BROWSERS:
            supported = ", ".join(sorted(SUPPORTED_BROWSERS))
            raise ValueError(f"Unsupported browser '{browser_name}'. Choose one of: {supported}")

        self._playwright = sync_playwright().start()
        launch_kwargs = {
            "headless": self.config.headless,
            "slow_mo": self.config.slow_mo_ms,
        }

        if browser_name in {"chrome", "msedge"}:
            self._browser = self._playwright.chromium.launch(channel=browser_name, **launch_kwargs)
        elif browser_name == "firefox":
            self._browser = self._playwright.firefox.launch(**launch_kwargs)
        elif browser_name == "webkit":
            self._browser = self._playwright.webkit.launch(**launch_kwargs)
        else:
            self._browser = self._playwright.chromium.launch(**launch_kwargs)

        logger.info("Launched browser=%s headless=%s", browser_name, self.config.headless)
        return self._browser

    def new_context_and_page(self) -> tuple[BrowserContext, Page]:
        """Create a clean browser context and page with framework timeouts."""
        browser = self.start()
        context = browser.new_context(viewport={"width": 1366, "height": 860})
        context.set_default_timeout(self.config.timeout_ms)
        page = context.new_page()
        page.set_default_timeout(self.config.timeout_ms)
        return context, page

    def stop(self) -> None:
        """Close browser and stop Playwright runtime."""
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None
            logger.info("Stopped Playwright browser session")
