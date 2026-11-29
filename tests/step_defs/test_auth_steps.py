"""Step definitions for authentication and session BDD scenarios."""

from __future__ import annotations

from typing import Any

import allure
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../features/auth.feature")


@given("the user opens the KitDesk sign-in page")
def open_login(pages: dict[str, Any]) -> None:
    pages["login"].open()


@when(parsers.parse('the user signs in with Excel case "{case_id}" from "{sheet}"'))
def login_from_excel(
    case_id: str,
    sheet: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    case = data_manager.get_case("excel", sheet, case_id)
    scenario_context["auth_case"] = case
    attach_case_data(case, f"excel_{sheet}_{case_id}")
    allure.dynamic.feature("Authentication")
    allure.dynamic.story(f"Excel case: {case_id}")
    pages["login"].login(str(case["email"]), str(case["password"]))


@then("the authentication outcome matches the Excel case")
def verify_excel_auth(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    case = scenario_context["auth_case"]
    if case["expected_status"] == "logged_in":
        pages["login"].expect_logged_in(str(case["expected_text"]))
    else:
        err = pages["login"].error_message()
        assert str(case["expected_text"]).lower() in err.lower()


@when(parsers.parse('the user signs in with Database case "{case_id}" from "{table}"'))
def login_from_db(
    case_id: str,
    table: str,
    pages: dict[str, Any],
    data_manager: Any,
    scenario_context: dict[str, Any],
    attach_case_data: Any,
) -> None:
    case = data_manager.get_case("db", table, case_id)
    scenario_context["db_user"] = case
    attach_case_data(case, f"db_{table}_{case_id}")
    allure.dynamic.feature("Authentication")
    allure.dynamic.story(f"Database login: {case_id}")
    pages["login"].login(str(case["email"]), str(case["password"]))


@then("the header shows the signed-in student from Database")
def verify_db_user_badge(pages: dict[str, Any], scenario_context: dict[str, Any]) -> None:
    case = scenario_context["db_user"]
    pages["login"].expect_logged_in(str(case["expected_name"]))


@when("the user signs out from KitDesk")
def sign_out(pages: dict[str, Any]) -> None:
    pages["catalog"].sign_out()


@then("the browser returns to the sign-in screen")
def verify_logged_out(pages: dict[str, Any]) -> None:
    pages["login"].expect_path("/login")
