# Contributing to Omni-Test-Framework

## Branching Convention

- `feat/<short-name>` for new page objects, data providers, or Gherkin scenarios
- `fix/<short-name>` for selector or runner bug fixes
- `docs/<short-name>` for setup, architecture, or workflow updates

## Code Standards

- Keep Playwright locators inside `src/omni_framework/domains/web/pages/` (Page Object Model).
- Keep core data providers, logging, and browser factory independent of KitDesk routes so future domains (`api`, `mobile`) can reuse `omni_framework.core`.
- Run `python scripts/run_tests.py --clean-reports` before opening a Pull Request.
