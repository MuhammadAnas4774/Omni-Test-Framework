# Omni-Test-Framework

**Omni-Test-Framework** is a modular test automation framework built on **Playwright**, **pytest-bdd** (Gherkin), **Page Object Model (POM)**, multi-source test data providers (**Excel**, **SQLite / PostgreSQL**, and **Redis**), and **Allure** reporting.

This repository also includes **KitDesk**, a self-contained campus lab-kit checkout web application (`FastAPI` + `Jinja2` + `SQLite`) used to exercise login, search, tray checkout, custom request submission, and order ledger verification end to end.

## Team

- **Muhammad Anas** (`23F-3094`)
- **Usman Bajwa** (`23F-3010`)
- **Repository:** `https://github.com/MuhammadAnas4774/Omni-Test-Framework.git`

## Repository Structure

```text
Omni-Test-Framework/
├── app/                              # KitDesk web application under test
│   ├── main.py                       # FastAPI routes, session auth, API endpoints
│   ├── db.py                         # SQLite schema and baseline seeder
│   ├── static/styles.css             # Ledger UI styling
│   └── templates/                    # Jinja2 HTML views
├── src/omni_framework/
│   ├── core/                         # Domain-agnostic automation backbone
│   │   ├── config.py                 # Environment-backed FrameworkConfig
│   │   ├── browser_factory.py        # Chromium, Firefox, WebKit, Chrome, Edge launcher
│   │   ├── domain_registry.py        # DomainAdapter registry (Web UI now; API/Mobile ready)
│   │   ├── logger.py                 # Per-scenario log capture attached to Allure
│   │   ├── reporting.py              # Allure attachments & environment metadata
│   │   └── data/                     # DataProvider interface + TestDataManager
│   │       ├── excel_provider.py     # openpyxl workbook adapter
│   │       ├── db_provider.py        # SQLite and PostgreSQL SQL adapter
│   │       └── redis_provider.py     # Live Redis with FakeRedis fallback
│   └── domains/web/                  # Web UI Page Object Model layer
│       ├── base_page.py
│       └── pages/                    # Login, Catalog, Checkout, Request, Orders
├── data/
│   ├── seed_all.py                   # Generates test_data.xlsx, omni_test.db, Redis fixtures
│   ├── test_data.xlsx
│   └── omni_test.db
├── tests/
│   ├── conftest.py                   # Starts KitDesk, resets DB per test, captures screenshots
│   ├── features/                     # Gherkin .feature specs with Scenario Outlines
│   ├── step_defs/                    # pytest-bdd step bindings
│   └── unit/                         # Core data provider and DomainRegistry unit tests
├── scripts/
│   ├── run_tests.py                  # One-command runner + Allure & HTML report builder
│   └── build_html_summary.py         # Offline HTML summary generated from Allure JSON
├── docs/
│   ├── architecture.md
│   ├── writing-tests.md
│   └── github-workflow.md
└── .github/                          # CI, auto-merge, Allure Pages deploy, issue/PR templates
```

## Quick Setup

### 1. Install dependencies and browsers

```bash
pip install -r requirements.txt
python -m playwright install chromium firefox
```

Optional (for static Allure 3 HTML generation without Java):

```bash
npm install -g allure@3.33.0
```

### 2. Seed Excel, SQLite, and Redis fixtures

```bash
python data/seed_all.py
```

### 3. Run the automated suite

`pytest` starts an embedded KitDesk server on a free local port automatically and resets application state before every UI test.

```bash
# Default Chromium headless run with Allure output
python scripts/run_tests.py --clean-reports

# Run on Firefox visibly
python scripts/run_tests.py --browser firefox --headed

# Run only smoke tests or core unit tests
pytest -m smoke
pytest -m unit
```

### 4. View reports

- **Allure HTML report:** open `reports/allure-report/index.html` via `allure open reports/allure-report` (or check GitHub Pages / CI artifacts).
- **Offline HTML summary:** open `reports/html-summary/index.html` directly in any browser.
- **Screenshots & logs:** captured under `reports/screenshots/` and attached to every Allure scenario result.

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `OMNI_BROWSER` | `chromium` | `chromium`, `firefox`, `webkit`, `chrome`, or `msedge` |
| `OMNI_HEADLESS` | `true` | `true` or `false` |
| `OMNI_EXTERNAL_URL` | unset | Point tests at an already running KitDesk instance instead of starting the embedded server |
| `OMNI_REDIS_URL` | `redis://127.0.0.1:6379/0` | Live Redis connection URL |
| `OMNI_REDIS_MODE` | `auto` | `live`, `embedded` (FakeRedis), or `auto` (live with FakeRedis fallback) |
| `OMNI_DB_URL` | unset | Optional PostgreSQL DSN; defaults to `data/omni_test.db` (SQLite) |
| `OMNI_CAPTURE_EVIDENCE` | `true` | Save screenshots on passing UI runs as well as failures |

## Further Documentation

- [Architecture and Design Decisions](docs/architecture.md)
- [Writing Tests and Adding Data Sources](docs/writing-tests.md)
- [GitHub Collaboration and CI/CD Workflows](docs/github-workflow.md)
- [Contribution Guidelines](CONTRIBUTING.md)
