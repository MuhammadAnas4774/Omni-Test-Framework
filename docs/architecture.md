# Architecture and Design Decisions

Omni-Test-Framework splits test orchestration, test data loading, and UI interactions into distinct layers so the core runner can support additional domains (such as API or mobile testing) without rewriting existing test infrastructure.

## Layer Overview

```text
  Gherkin (.feature) + Step Definitions (tests/step_defs/)
               │
               ├──► Page Object Model (src/omni_framework/domains/web/)
               │            └──► BrowserFactory (Playwright) ──► KitDesk Web App
               │
               └──► TestDataManager (src/omni_framework/core/data/)
                            ├──► ExcelDataProvider (openpyxl)
                            ├──► DatabaseDataProvider (SQLite / PostgreSQL)
                            └──► RedisDataProvider (redis-py / FakeRedis)
```

## Key Design Decisions

### 1. Domain-Agnostic Core (`DomainRegistry`)
The project roadmap expands beyond Web UI across multiple testing domains. Instead of coupling `conftest.py` directly to Playwright browser globals, `src/omni_framework/core/domain_registry.py` defines a `DomainAdapter` contract (`setup` and `teardown`). `WebDomainAdapter` registers under `"web"` today. Adding an `"api"` or `"mobile"` domain later only requires implementing `DomainAdapter` and calling `registry.register(...)`.

### 2. Playwright + `pytest-bdd` over Legacy WebDriver
Playwright executes Chromium, Firefox, and WebKit through a single API with auto-waiting locators (`get_by_test_id`), eliminating explicit `time.sleep` calls. Pairing Playwright with `pytest-bdd` uses the official Gherkin parser while retaining pytest fixtures, markers (`smoke`, `unit`), and `allure-pytest` hooks.

### 3. Page Object Model (POM)
All selectors and DOM interactions stay inside `src/omni_framework/domains/web/pages/`:
- `LoginPage` (`/login`)
- `CatalogPage` (`/catalog`)
- `CheckoutPage` (`/checkout`)
- `RequestPage` (`/request`)
- `OrdersPage` (`/orders`)

Every class inherits common navigation, wait, and `data-testid` helpers from `BasePage`. Step definitions invoke domain methods such as `pages["catalog"].search(...)` or `pages["checkout"].submit_reservation(...)`, so a markup change only requires updating one Page Object file.

### 4. Strategy / Adapter Pattern for Test Data
Test data lives across three backends required by the specification:
- **Excel (`data/test_data.xlsx`)** via `ExcelDataProvider`: suited for tabular `Scenario Outline` inputs (`login_users`, `search_queries`, `request_forms`).
- **Database (`data/omni_test.db` or PostgreSQL via `OMNI_DB_URL`)** via `DatabaseDataProvider`: handles structured checkout records and relational lookups.
- **Redis (`OMNI_REDIS_URL`)** via `RedisDataProvider`: stores JSON session profiles and requisition drafts under `<namespace>:<case_id>`. When `OMNI_REDIS_MODE=auto` is active on a workstation without a Redis daemon, the provider logs the fallback and switches to `fakeredis` while keeping the `redis-py` API identical. In GitHub Actions CI, a `redis:7-alpine` service runs with `OMNI_REDIS_MODE=live`.

All three providers implement `DataProvider` (`connect`, `get_records`, `get_record_by_key`, `write_record`, `close`) and register into `TestDataManager`.

### 5. Deterministic Test Isolation
`tests/conftest.py` launches KitDesk in a background thread on a free localhost port and calls `POST /api/reset` before each UI scenario. Every test starts against clean seeded inventory and user state, preventing cross-test side effects regardless of execution order.

### 6. Automatic Allure Observability
During every scenario, `ScenarioLogCapture` records framework log lines and `pytest_runtest_makereport` captures the test outcome. Failures (and passing runs when `OMNI_CAPTURE_EVIDENCE=true`) attach a full-page Playwright PNG screenshot, captured logs, and the active JSON fixture row directly into `reports/allure-results`.
