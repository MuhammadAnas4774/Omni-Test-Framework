"""Build a clean, self-contained HTML test summary directly from allure-results JSON files."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def parse_allure_results(results_dir: Path) -> dict[str, Any]:
    """Read Allure result JSON files and environment properties into summary metrics."""
    cases: list[dict[str, Any]] = []
    for path in sorted(results_dir.glob("*-result.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        labels = {item["name"]: item["value"] for item in payload.get("labels", []) if "name" in item}
        start = payload.get("start", 0)
        stop = payload.get("stop", start)
        duration_ms = max(0, int(stop - start))
        attachments = [att.get("name", "") for att in payload.get("attachments", [])]
        cases.append(
            {
                "name": payload.get("name", path.stem),
                "status": payload.get("status", "unknown"),
                "feature": labels.get("feature", labels.get("parentSuite", "General")),
                "story": labels.get("story", ""),
                "duration_ms": duration_ms,
                "attachments": attachments,
                "message": (payload.get("statusDetails") or {}).get("message", ""),
            }
        )

    env_map: dict[str, str] = {}
    env_file = results_dir / "environment.properties"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                env_map[k.strip()] = v.strip()

    counts = {
        "total": len(cases),
        "passed": sum(1 for c in cases if c["status"] == "passed"),
        "failed": sum(1 for c in cases if c["status"] == "failed"),
        "broken": sum(1 for c in cases if c["status"] == "broken"),
        "skipped": sum(1 for c in cases if c["status"] == "skipped"),
    }
    return {"cases": cases, "counts": counts, "env": env_map}


def build_summary_report(results_dir: Path, output_html: Path) -> Path:
    """Render an offline-viewable HTML execution report from Allure JSON output."""
    data = parse_allure_results(results_dir)
    counts = data["counts"]
    pass_rate = (counts["passed"] / counts["total"] * 100.0) if counts["total"] else 0.0
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    env_rows = "".join(
        f"<tr><th>{html.escape(k)}</th><td class='mono'>{html.escape(v)}</td></tr>"
        for k, v in data["env"].items()
    )

    case_rows = []
    for item in data["cases"]:
        badge_cls = "ok" if item["status"] == "passed" else "fail"
        att_text = ", ".join(item["attachments"]) if item["attachments"] else "none"
        case_rows.append(
            "<tr>"
            f"<td>{html.escape(item['feature'])}</td>"
            f"<td><strong>{html.escape(item['name'])}</strong><br><span class='muted'>{html.escape(item['story'])}</span></td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(item['status'].upper())}</span></td>"
            f"<td class='mono'>{item['duration_ms']} ms</td>"
            f"<td class='muted'>{html.escape(att_text)}</td>"
            "</tr>"
        )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Omni-Test-Framework Execution Summary</title>
  <style>
    body {{ font-family: "Segoe UI", system-ui, sans-serif; margin: 0; background: #f6f3ec; color: #181a1f; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; padding: 28px 20px; }}
    .card {{ background: #fff; border: 1px solid #d8d1c4; border-radius: 6px; padding: 18px; margin-bottom: 18px; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }}
    .metric {{ background: #fff; border: 1px solid #d8d1c4; border-radius: 6px; padding: 14px; }}
    .metric .num {{ font-size: 26px; font-weight: 700; font-family: ui-monospace, Consolas, monospace; }}
    .metric .lbl {{ font-size: 12px; color: #565b66; text-transform: uppercase; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
    th, td {{ text-align: left; padding: 9px 8px; border-bottom: 1px solid #d8d1c4; vertical-align: top; }}
    th {{ font-size: 12px; color: #565b66; text-transform: uppercase; }}
    .mono {{ font-family: ui-monospace, Consolas, monospace; }}
    .muted {{ color: #565b66; font-size: 12px; }}
    .badge {{ display: inline-block; padding: 2px 7px; border-radius: 3px; font-family: ui-monospace, Consolas, monospace; font-size: 12px; }}
    .badge.ok {{ background: #f0fdf4; color: #166534; border: 1px solid #bbf7d0; }}
    .badge.fail {{ background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h1 style="margin:0 0 6px;">Omni-Test-Framework Execution Report</h1>
      <div class="muted">Target: KitDesk Web Application | Generated: {generated_at}</div>
    </div>
    <div class="grid">
      <div class="metric"><div class="num">{counts['total']}</div><div class="lbl">Total Tests</div></div>
      <div class="metric"><div class="num" style="color:#166534;">{counts['passed']}</div><div class="lbl">Passed</div></div>
      <div class="metric"><div class="num" style="color:#991b1b;">{counts['failed'] + counts['broken']}</div><div class="lbl">Failed / Broken</div></div>
      <div class="metric"><div class="num">{pass_rate:.1f}%</div><div class="lbl">Pass Rate</div></div>
    </div>
    <div class="card">
      <h2 style="margin-top:0; font-size:17px;">Environment</h2>
      <table>{env_rows}</table>
    </div>
    <div class="card">
      <h2 style="margin-top:0; font-size:17px;">Scenario Results</h2>
      <table>
        <thead><tr><th>Feature</th><th>Scenario / Test</th><th>Status</th><th>Duration</th><th>Allure Attachments</th></tr></thead>
        <tbody>{''.join(case_rows)}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(doc, encoding="utf-8")
    return output_html
