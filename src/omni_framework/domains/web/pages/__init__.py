"""Page Objects for the KitDesk web application."""

from omni_framework.domains.web.pages.catalog_page import CatalogPage
from omni_framework.domains.web.pages.checkout_page import CheckoutPage
from omni_framework.domains.web.pages.login_page import LoginPage
from omni_framework.domains.web.pages.orders_page import OrdersPage
from omni_framework.domains.web.pages.request_page import RequestPage

__all__ = [
    "LoginPage",
    "CatalogPage",
    "CheckoutPage",
    "RequestPage",
    "OrdersPage",
]
