"""Step definitions for catalog search, filtering, and sorting BDD scenarios."""

from __future__ import annotations

from typing import Any

import allure
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../features/catalog_search.feature")


@given("a student is signed in on the KitDesk catalog")
def student_signed_in_catalog(pages: dict[str, Any]) -> None:
    pages["login"].open()
    pages["login"].login("student@kitdesk.edu", "Pass123!")
    pages["login"].expect_logged_in("Muhammad Anas")


@when(parsers.parse('the student runs catalog search for Excel case "{case_id}" from "{sheet}"'))
def run_excel_search(
    case_id: str,
    sheet: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    case = data_manager.get_case("excel", sheet, case_id)
    scenario_context["search_case"] = case
    attach_case_data(case, f"excel_{sheet}_{case_id}")
    allure.dynamic.feature("Catalog Search")
    allure.dynamic.story(f"Excel search case: {case_id}")

    in_stock = str(case["in_stock_only"]).strip().lower() == "true"
    pages["catalog"].search(
        query=str(case["query"]),
        category=str(case["category"]),
        in_stock_only=in_stock,
    )


@then("the catalog results match the Excel expectation")
def verify_excel_search(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    case = scenario_context["search_case"]
    expect_empty = str(case["expect_empty"]).strip().lower() == "true"
    if expect_empty:
        pages["catalog"].expect_empty_state()
        assert pages["catalog"].visible_skus() == []
    else:
        skus = pages["catalog"].visible_skus()
        assert str(case["expected_sku"]) in skus


@when("the student sorts the catalog by deposit ascending")
def sort_by_deposit(pages: dict[str, Any]) -> None:
    allure.dynamic.feature("Catalog Search")
    allure.dynamic.story("Deposit sorting and stock state")
    pages["catalog"].search(query="", category="All", in_stock_only=False, sort="deposit_asc")


@then(parsers.parse('out-of-stock kit "{sku}" cannot be added to the tray'))
def verify_out_of_stock_disabled(sku: str, pages: dict[str, Any]) -> None:
    assert "Out of stock" in pages["catalog"].stock_label(sku)
    assert pages["catalog"].is_add_disabled(sku) is True


@then(parsers.parse('the first visible kit is "{sku}"'))
def verify_first_visible_kit(sku: str, pages: dict[str, Any]) -> None:
    skus = pages["catalog"].visible_skus()
    assert skus and skus[0] == sku
