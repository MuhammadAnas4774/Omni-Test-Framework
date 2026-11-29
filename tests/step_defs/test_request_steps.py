"""Step definitions for custom component request form BDD scenarios."""

from __future__ import annotations

from typing import Any

import allure
import requests
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../features/custom_request.feature")


@given("a student is signed in on the custom request page")
def signed_in_request_page(pages: dict[str, Any]) -> None:
    pages["login"].open()
    pages["login"].login("student@kitdesk.edu", "Pass123!")
    pages["login"].expect_logged_in("Muhammad Anas")
    pages["request"].open()


@when(parsers.parse('the student submits request Excel case "{case_id}" from "{sheet}"'))
def submit_excel_request(
    case_id: str,
    sheet: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    case = data_manager.get_case("excel", sheet, case_id)
    scenario_context["request_case"] = case
    attach_case_data(case, f"excel_{sheet}_{case_id}")
    allure.dynamic.feature("Custom Component Requests")
    allure.dynamic.story(f"Excel form case: {case_id}")

    agree = str(case["agree_policy"]).strip().lower() == "true"
    pages["request"].submit_request(
        requester_name=str(case["requester_name"]),
        contact_email=str(case["contact_email"]),
        roll_number=str(case["roll_number"]),
        category=str(case["category"]),
        item_title=str(case["item_title"]),
        quantity=str(case["quantity"]),
        priority=str(case["priority"]),
        justification=str(case["justification"]),
        agree_policy=agree,
    )


@then("the request submission outcome matches the Excel case")
def verify_excel_request_outcome(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    case = scenario_context["request_case"]
    if case["expected_outcome"] == "success":
        ticket = pages["request"].expect_ticket_created()
        assert ticket.startswith(str(case["expected_message"]))
    else:
        err = pages["request"].error_message()
        assert str(case["expected_message"]).lower() in err.lower()


@given(parsers.parse('a student loads custom request draft "{case_id}" from Redis "{namespace}"'))
def load_redis_request_draft(
    case_id: str,
    namespace: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    draft = data_manager.get_case("redis", namespace, case_id)
    scenario_context["redis_draft"] = draft
    attach_case_data(draft, f"redis_{namespace}_{case_id}")
    allure.dynamic.feature("Custom Component Requests")
    allure.dynamic.story(f"Redis draft: {case_id}")

    pages["login"].open()
    pages["login"].login(str(draft["email"]), str(draft["password"]))
    pages["login"].expect_logged_in()
    pages["request"].open()


@when("the student submits the Redis requisition draft")
def submit_redis_draft(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    draft = scenario_context["redis_draft"]
    pages["request"].submit_request(
        requester_name=str(draft["requester_name"]),
        contact_email=str(draft["contact_email"]),
        roll_number=str(draft["roll_number"]),
        category=str(draft["category"]),
        item_title=str(draft["item_title"]),
        quantity=str(draft["quantity"]),
        priority=str(draft["priority"]),
        justification=str(draft["justification"]),
        agree_policy=True,
    )
    scenario_context["ticket_code"] = pages["request"].expect_ticket_created()


@then("the new ticket is visible on the Orders page and via the orders API")
def verify_ticket_in_orders_and_api(
    pages: dict[str, Any],
    scenario_context: dict[str, Any],
    base_url: str,
) -> None:
    draft = scenario_context["redis_draft"]
    ticket_code = scenario_context["ticket_code"]

    pages["orders"].open()
    pages["orders"].expect_request_visible(ticket_code)

    resp = requests.get(
        f"{base_url}/api/orders",
        params={"roll_number": str(draft["roll_number"])},
        timeout=5,
    )
    resp.raise_for_status()
    tickets = [row["ticket_code"] for row in resp.json()["custom_requests"]]
    assert ticket_code in tickets
