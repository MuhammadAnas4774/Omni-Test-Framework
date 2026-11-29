"""Page Object for the KitDesk custom component request form (/request)."""

from __future__ import annotations

from playwright.sync_api import expect

from omni_framework.domains.web.base_page import BasePage


class RequestPage(BasePage):
    """Encapsulates custom component & print requisition form submission."""

    path = "/request"

    def submit_request(
        self,
        requester_name: str,
        contact_email: str,
        roll_number: str,
        category: str,
        item_title: str,
        quantity: str,
        priority: str,
        justification: str,
        agree_policy: bool = True,
    ) -> None:
        """Populate every form control and submit the custom request."""
        self.logger.info("Submitting custom request title=%r qty=%s", item_title, quantity)
        self.fill_testid("req-name", requester_name)
        self.fill_testid("req-email", contact_email)
        self.fill_testid("req-roll", roll_number)
        self.by_testid("req-category").select_option(category)
        self.fill_testid("req-title", item_title)
        self.fill_testid("req-qty", str(quantity))
        self.by_testid("req-priority").select_option(priority)
        self.fill_testid("req-justification", justification)

        policy_box = self.by_testid("req-policy")
        if agree_policy and not policy_box.is_checked():
            policy_box.check()
        elif not agree_policy and policy_box.is_checked():
            policy_box.uncheck()

        self.click_testid("submit-request")

    def expect_ticket_created(self) -> str:
        """Assert confirmation alert appears and return generated ticket code."""
        banner = self.by_testid("request-success")
        expect(banner).to_be_visible()
        return self.by_testid("ticket-code").inner_text().strip()

    def error_message(self) -> str:
        """Assert validation error appears and return its text."""
        err = self.by_testid("request-error")
        expect(err).to_be_visible()
        return err.inner_text().strip()
