"""Page Object for KitDesk request tray and checkout page (/checkout)."""

from __future__ import annotations

from playwright.sync_api import expect

from omni_framework.domains.web.base_page import BasePage


class CheckoutPage(BasePage):
    """Encapsulates tray quantity edits and reservation submission."""

    path = "/checkout"

    def increment_qty(self, sku: str) -> None:
        """Increase tray quantity for `sku`."""
        self.click_testid(f"qty-inc-{sku}")

    def decrement_qty(self, sku: str) -> None:
        """Decrease tray quantity for `sku`."""
        self.click_testid(f"qty-dec-{sku}")

    def remove_item(self, sku: str) -> None:
        """Remove `sku` completely from tray."""
        self.click_testid(f"remove-{sku}")

    def item_qty(self, sku: str) -> int:
        """Read current tray quantity for `sku`."""
        return int(self.by_testid(f"qty-val-{sku}").inner_text().strip())

    def total_deposit_text(self) -> str:
        """Return formatted tray deposit text."""
        return self.by_testid("tray-total").inner_text().strip()

    def submit_reservation(
        self,
        full_name: str,
        roll_number: str,
        lab_room: str = "Embedded Systems Lab",
        pickup_method: str = "counter",
        notes: str = "",
    ) -> None:
        """Fill checkout form and confirm reservation."""
        self.logger.info(
            "Submitting reservation roll=%s room=%s method=%s",
            roll_number,
            lab_room,
            pickup_method,
        )
        self.fill_testid("checkout-name", full_name)
        self.fill_testid("checkout-roll", roll_number)
        self.by_testid("checkout-room").select_option(lab_room)
        if pickup_method == "locker":
            self.click_testid("pickup-locker")
        else:
            self.click_testid("pickup-counter")
        self.fill_testid("checkout-notes", notes)
        self.click_testid("submit-checkout")

    def expect_receipt(self) -> str:
        """Assert reservation confirmation receipt is displayed and return Order ID."""
        receipt = self.by_testid("checkout-receipt")
        expect(receipt).to_be_visible()
        return self.by_testid("receipt-order-code").inner_text().strip()

    def error_message(self) -> str:
        """Return checkout validation error message."""
        err = self.by_testid("checkout-error")
        expect(err).to_be_visible()
        return err.inner_text().strip()
