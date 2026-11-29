# Sample Allure and Summary Report

This directory stores a committed snapshot from running the full suite on Chromium (`21 passed in 21.20s`, `0 failed`).

- [Offline HTML Execution Summary](index.html)
- [Allure 3.33.0 Dashboard Capture](allure_dashboard.png)
- [KitDesk Catalog Capture](kitdesk_catalog.png)
- [KitDesk Checkout Receipt Capture](kitdesk_receipt.png)

To regenerate the full interactive Allure 3 HTML site locally:

```bash
python scripts/run_tests.py --browser chromium --clean-reports
allure open reports/allure-report
```
