# Writing Tests and Extending Data Sources

## 1. Adding a New Page Object

Create a subclass of `BasePage` under `src/omni_framework/domains/web/pages/` and keep all `data-testid` selectors inside its methods:

```python
from omni_framework.domains.web.base_page import BasePage
from playwright.sync_api import expect

class ProfilePage(BasePage):
    path = "/profile"

    def expect_roll_number(self, expected_roll: str) -> None:
        expect(self.by_testid("profile-roll")).to_contain_text(expected_roll)
```

Expose the new page inside the `pages` fixture in `tests/conftest.py`.

## 2. Writing a Gherkin Feature with `Scenario Outline`

Place `.feature` files in `tests/features/`. Pass external dataset identifiers (`<case_id>`) in the `Examples:` table so Gherkin scenarios stay readable while fetching rich rows from Excel, SQLite/PostgreSQL, or Redis:

```gherkin
@catalog
Feature: Kit Catalog Search

  Scenario Outline: Search kits from Excel fixture
    Given a student is signed in on the KitDesk catalog
    When the student runs catalog search for Excel case "<case_id>" from "search_queries"
    Then the catalog results match the Excel expectation

    Examples:
      | case_id         |
      | esp32_search    |
      | sensor_category |
```

Bind the feature inside `tests/step_defs/` using `pytest_bdd.scenarios("../features/<name>.feature")` and inject `data_manager`, `pages`, and `scenario_context`.

## 3. Fetching Data Across Excel, Database, and Redis

Every data backend shares the same `TestDataManager` methods:

```python
# Excel sheet lookup
auth_row = data_manager.get_case("excel", "login_users", "valid_student")

# Database table lookup
checkout_row = data_manager.get_case("db", "checkout_cases", "valid_counter_checkout")

# Redis key-namespace lookup
redis_bundle = data_manager.get_case("redis", "session_profiles", "anas_checkout_bundle")
```

To add a fourth data provider (for example, CSV or REST fixture API), subclass `DataProvider` from `omni_framework.core.data.base`, implement `connect`, `get_records`, `get_record_by_key`, `write_record`, and `close`, and call `manager.register(your_provider)` inside `tests/conftest.py`.

## 4. Running Targeted Subsets

```bash
# Run only authentication scenarios
pytest -m auth

# Run unit tests for data providers and DomainRegistry
pytest -m unit

# Run against Firefox and build static HTML + Allure reports
python scripts/run_tests.py --browser firefox --clean-reports
```
