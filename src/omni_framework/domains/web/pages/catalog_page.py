"""Page Object for the KitDesk searchable hardware catalog (/catalog)."""

from __future__ import annotations

from playwright.sync_api import expect

from omni_framework.domains.web.base_page import BasePage


class CatalogPage(BasePage):
    """Encapsulates search, filtering, sorting, and add-to-tray actions."""

    path = "/catalog"

    def search(
        self,
        query: str = "",
        category: str = "All",
        in_stock_only: bool = False,
        sort: str = "name_asc",
    ) -> None:
        """Apply filter criteria and submit the search bar."""
        self.logger.info(
            "Searching catalog query=%r category=%s in_stock=%s sort=%s",
            query,
            category,
            in_stock_only,
            sort,
        )
        self.fill_testid("search-input", query)
        self.by_testid("category-select").select_option(category)
        self.by_testid("sort-select").select_option(sort)

        checkbox = self.by_testid("instock-checkbox")
        if in_stock_only and not checkbox.is_checked():
            checkbox.check()
        elif not in_stock_only and checkbox.is_checked():
            checkbox.uncheck()

        self.click_testid("search-submit")

    def clear_filters(self) -> None:
        """Reset all catalog filters."""
        self.click_testid("reset-filters")

    def visible_skus(self) -> list[str]:
        """Return SKU badges currently visible in the catalog grid."""
        cards = self.page.locator("[data-testid^='kit-card-']")
        skus: list[str] = []
        for idx in range(cards.count()):
            attr = cards.nth(idx).get_attribute("data-testid") or ""
            skus.append(attr.removeprefix("kit-card-"))
        return skus

    def add_to_tray(self, sku: str) -> None:
        """Click Add to tray on the kit card matching `sku`."""
        self.logger.info("Adding SKU %s to tray", sku)
        self.click_testid(f"add-item-{sku}")

    def is_add_disabled(self, sku: str) -> bool:
        """Check whether the Add button is disabled (e.g., out of stock)."""
        return self.by_testid(f"add-item-{sku}").is_disabled()

    def stock_label(self, sku: str) -> str:
        """Return stock label text for `sku`."""
        return self.by_testid(f"stock-{sku}").inner_text().strip()

    def expect_empty_state(self) -> None:
        """Assert the no-results card is visible."""
        expect(self.by_testid("empty-catalog")).to_be_visible()
