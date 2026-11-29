# GitHub Workflow and Collaboration Guide

## Repository Policy

- **Visibility:** Private repository at `https://github.com/MuhammadAnas4774/Omni-Test-Framework.git`.
- **Team Members:** Muhammad Anas (`23F-3094`) and Usman Bajwa (`23F-3010`).
- **Protected `main` Branch:** Changes enter `main` through feature branches and Pull Requests after CI checks pass.

## Issue Tracking and Task Breakdown

Break every feature, page object, data adapter, or documentation update into an issue using `.github/ISSUE_TEMPLATE/feature_task.md` or `bug_report.md`. Assign each issue to a member before creating a branch so commits and PRs trace back to specific tasks.

## Branching and Pull Request Flow

1. Create a task branch from `main`:
   ```bash
   git checkout main && git pull
   git checkout -b feat/catalog-search-bdd
   ```
2. Commit modular changes with clear messages referencing the issue (`#12`).
3. Verify locally before pushing:
   ```bash
   python scripts/run_tests.py --clean-reports
   ```
4. Open a Pull Request using `.github/PULL_REQUEST_TEMPLATE.md` and request peer review.

## Automated GitHub Actions Pipelines

### 1. Cross-Browser CI (`.github/workflows/ci.yml`)
- **Triggers:** `pull_request` on `main`, `push` on `main` (runs automatically whenever a branch is merged), and manual `workflow_dispatch`.
- **Linux Matrix (`chromium`, `firefox`):** Starts a live `redis:7-alpine` container (`OMNI_REDIS_MODE=live`), seeds data sources, runs the full `pytest` suite, builds the Allure 3 HTML report and offline summary, and uploads artifacts.
- **Windows Job (`windows-latest`):** Runs `smoke` and `unit` tests on Windows Chromium to confirm cross-platform compatibility.

### 2. Auto-Merge & Allure Deployment (`.github/workflows/deploy-report.yml`)
- **PR Auto-Merge:** Pull requests tagged with the `auto-merge` label enable squash auto-merge via `gh pr merge --auto --squash` once CI status checks succeed.
- **Allure Report Deployment:** On every merge (`push`) to `main`, the workflow executes the suite against live Redis, generates `reports/allure-report`, and deploys the interactive report site to **GitHub Pages**.

### Enabling GitHub Pages & Auto-Merge Once on GitHub
1. Open **Settings -> General -> Pull Requests** and enable **Allow auto-merge**.
2. Open **Settings -> Pages -> Source** and select **GitHub Actions**.
3. Open **Settings -> Branches -> Add branch protection rule** for `main` and require status checks from `CI Cross-Browser Tests` before merging.
