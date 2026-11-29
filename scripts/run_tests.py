"""CLI runner that seeds data, executes pytest + BDD tests, and builds Allure + HTML reports."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(ROOT_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "src"))

from data.seed_all import main as seed_data_main
from scripts.build_html_summary import build_summary_report


def _find_allure_cli() -> str | None:
    for candidate in ("allure", "allure.cmd"):
        found = shutil.which(candidate)
        if found:
            return found
    local_allure = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "nodejs" / "allure.cmd"
    if local_allure.exists():
        return str(local_allure)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Omni-Test-Framework suite and build reports.")
    parser.add_argument("--browser", default="chromium", choices=["chromium", "firefox", "webkit", "chrome", "msedge"])
    parser.add_argument("--headed", action="store_true", help="Run browser visibly instead of headless.")
    parser.add_argument("--marker", default="", help="Optional pytest -m marker filter (e.g. smoke, unit).")
    parser.add_argument("--clean-reports", action="store_true", help="Remove previous Allure results before running.")
    args = parser.parse_args()

    os.environ["OMNI_BROWSER"] = args.browser
    os.environ["OMNI_HEADLESS"] = "false" if args.headed else "true"

    reports_dir = ROOT_DIR / "reports"
    allure_results = reports_dir / "allure-results"
    allure_report = reports_dir / "allure-report"
    html_summary = reports_dir / "html-summary" / "index.html"

    if args.clean_reports and allure_results.exists():
        shutil.rmtree(allure_results)
    allure_results.mkdir(parents=True, exist_ok=True)

    seed_data_main()

    pytest_cmd = [sys.executable, "-m", "pytest", f"--alluredir={allure_results}"]
    if args.marker:
        pytest_cmd.extend(["-m", args.marker])

    print("Running:", " ".join(pytest_cmd))
    result = subprocess.run(pytest_cmd, cwd=str(ROOT_DIR))

    allure_cli = _find_allure_cli()
    if allure_cli:
        if allure_report.exists():
            shutil.rmtree(allure_report)
        gen_cmd = [allure_cli, "generate", str(allure_results), "-o", str(allure_report)]
        print("Generating Allure HTML report:", " ".join(gen_cmd))
        subprocess.run(gen_cmd, cwd=str(ROOT_DIR), check=False)
    else:
        print("Allure CLI not found on PATH; skipping static Allure HTML generation.")

    summary_path = build_summary_report(allure_results, html_summary)
    print(f"Standalone HTML summary written to: {summary_path}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
