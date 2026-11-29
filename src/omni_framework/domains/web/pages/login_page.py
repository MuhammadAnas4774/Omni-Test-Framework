"""Page Object for KitDesk sign-in screen (/login)."""

from __future__ import annotations

from playwright.sync_api import expect

from omni_framework.domains.web.base_page import BasePage


class LoginPage(BasePage):
    """Encapsulates interactions with the /login route."""

    path = "/login"

    def login(self, email: str, password: str) -> None:
        """Fill credentials and submit the sign-in form."""
        self.logger.info("Attempting login for email=%s", email)
        self.fill_testid("login-email", email)
        self.fill_testid("login-password", password)
        self.click_testid("login-submit")

    def expect_logged_in(self, expected_text: str | None = None) -> None:
        """Assert the user badge is visible after login."""
        badge = self.by_testid("user-badge")
        expect(badge).to_be_visible()
        if expected_text:
            expect(badge).to_contain_text(expected_text)

    def error_message(self) -> str:
        """Return text of the login error banner."""
        err = self.by_testid("login-error")
        expect(err).to_be_visible()
        return err.inner_text().strip()
