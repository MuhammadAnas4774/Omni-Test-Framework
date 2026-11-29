"""Step definitions for request tray management and checkout BDD scenarios."""

from __future__ import annotations

from typing import Any

import allure
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../features/checkout_flow.feature")


@given("a student is signed in on the KitDesk catalog")
def student_signed_in_for_checkout(pages: dict[str, Any]) -> None:
    pages["login"].open()
    pages["login"].login("student@kitdesk.edu", "Pass123!")
    pages["login"].expect_logged_in("Muhammad Anas")


@when(parsers.parse('the student executes checkout Database case "{case_id}" from "{table}"'))
def run_db_checkout(
    case_id: str,
    table: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    case = data_manager.get_case("db", table, case_id)
    scenario_context["checkout_case"] = case
    attach_case_data(case, f"db_{table}_{case_id}")
    allure.dynamic.feature("Checkout Flow")
    allure.dynamic.story(f"Database case: {case_id}")

    for _ in range(int(case["qty"])):
        pages["catalog"].add_to_tray(str(case["sku"]))

    pages["checkout"].open()
    pages["checkout"].submit_reservation(
        full_name=str(case["full_name"]),
        roll_number=str(case["roll_number"]),
        lab_room=str(case["lab_room"]),
        pickup_method=str(case["pickup_method"]),
        notes=str(case["notes"]),
    )


@then("the checkout result matches the Database expectation")
def verify_db_checkout(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    case = scenario_context["checkout_case"]
    if case["expected_status"] == "confirmed":
        order_code = pages["checkout"].expect_receipt()
        assert order_code.startswith(str(case["expected_token"]))
    else:
        err = pages["checkout"].error_message()
        assert str(case["expected_token"]) in err


@given(parsers.parse('the student loads Redis bundle "{case_id}" from "{namespace}"'))
def load_redis_bundle(
    case_id: str,
    namespace: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    bundle = data_manager.get_case("redis", namespace, case_id)
    scenario_context["redis_bundle"] = bundle
    attach_case_data(bundle, f"redis_{namespace}_{case_id}")
    allure.dynamic.feature("Checkout Flow")
    allure.dynamic.story(f"Redis bundle: {case_id}")

    pages["login"].open()
    pages["login"].login(str(bundle["email"]), str(bundle["password"]))
    pages["login"].expect_logged_in()


@when("the student adds the Redis bundle kit, increments its quantity, and confirms checkout")
def run_redis_checkout(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    bundle = scenario_context["redis_bundle"]
    sku = str(bundle["sku"])

    pages["catalog"].add_to_tray(sku)
    assert pages["catalog"].tray_count() == 1

    pages["checkout"].open()
    pages["checkout"].increment_qty(sku)
    assert pages["checkout"].item_qty(sku) == int(bundle["target_qty"])
    assert pages["checkout"].total_deposit_text() == str(bundle["expected_total_text"])

    pages["checkout"].submit_reservation(
        full_name=str(bundle["full_name"]),
        roll_number=str(bundle["roll_number"]),
        lab_room=str(bundle["lab_room"]),
        pickup_method=str(bundle["pickup_method"]),
        notes=str(bundle["notes"]),
    )
    scenario_context["order_code"] = pages["checkout"].expect_receipt()


@then("a confirmed reservation appears in the Orders ledger and reduces catalog stock")
def verify_redis_order_and_stock(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    bundle = scenario_context["redis_bundle"]
    order_code = scenario_context["order_code"]
    sku = str(bundle["sku"])

    pages["orders"].open()
    pages["orders"].expect_order_visible(order_code)

    pages["catalog"].open()
    expected_remaining = int(bundle["expected_initial_stock"]) - int(bundle["target_qty"])
    assert f"In stock: {expected_remaining}" == pages["catalog"].stock_label(sku)
