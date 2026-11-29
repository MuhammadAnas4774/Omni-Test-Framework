"""Page Object for the KitDesk order & custom request ledger (/orders)."""

from __future__ import annotations

from playwright.sync_api import expect

from omni_framework.domains.web.base_page import BasePage


class OrdersPage(BasePage):
    """Encapsulates inspection of confirmed kit checkouts and custom requests."""

    path = "/orders"

    def expect_order_visible(self, order_code: str) -> None:
        """Assert an order row matching `order_code` appears in the orders table."""
        expect(self.by_testid(f"order-row-{order_code}")).to_be_visible()

    def expect_request_visible(self, ticket_code: str) -> None:
        """Assert a custom request row matching `ticket_code` appears in the requests table."""
        expect(self.by_testid(f"request-row-{ticket_code}")).to_be_visible()
