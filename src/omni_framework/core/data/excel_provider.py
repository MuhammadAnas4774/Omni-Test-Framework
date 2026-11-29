"""Excel (.xlsx) test-data provider backed by openpyxl."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook

from omni_framework.core.data.base import DataProvider, matches_filters


class ExcelDataProvider(DataProvider):
    """Reads and writes tabular test-data sheets stored in an Excel workbook."""

    provider_name = "excel"

    def __init__(self, workbook_path: Path) -> None:
        self.workbook_path = Path(workbook_path)
        self._loaded = False

    def connect(self) -> None:
        """Verify workbook exists and can be opened."""
        if not self.workbook_path.exists():
            raise FileNotFoundError(f"Excel test-data workbook not found: {self.workbook_path}")
        wb = load_workbook(self.workbook_path, read_only=True, data_only=True)
        wb.close()
        self._loaded = True

    def _read_sheet(self, sheet_name: str) -> list[dict[str, Any]]:
        if not self._loaded:
            self.connect()
        wb = load_workbook(self.workbook_path, read_only=True, data_only=True)
        try:
            if sheet_name not in wb.sheetnames:
                raise KeyError(f"Worksheet '{sheet_name}' not found in {self.workbook_path.name}")
            ws = wb[sheet_name]
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                return []
            headers = [str(col).strip() for col in rows[0]]
            records: list[dict[str, Any]] = []
            for raw in rows[1:]:
                if all(cell is None or str(cell).strip() == "" for cell in raw):
                    continue
                record = {
                    headers[idx]: ("" if idx >= len(raw) or raw[idx] is None else raw[idx])
                    for idx in range(len(headers))
                }
                records.append(record)
            return records
        finally:
            wb.close()

    def get_records(
        self,
        source: str,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Read rows from worksheet `source` matching optional equality filters."""
        records = self._read_sheet(source)
        return [row for row in records if matches_filters(row, filters)]

    def get_record_by_key(
        self,
        source: str,
        key: str,
        key_field: str = "case_id",
    ) -> dict[str, Any]:
        """Return the first worksheet row where `key_field` equals `key`."""
        for row in self._read_sheet(source):
            if str(row.get(key_field, "")).strip() == str(key).strip():
                return row
        raise KeyError(f"Record '{key}' ({key_field}) not found in Excel sheet '{source}'")

    def write_record(self, source: str, record: dict[str, Any]) -> None:
        """Append a row to worksheet `source`, creating workbook or sheet if missing."""
        if self.workbook_path.exists():
            wb = load_workbook(self.workbook_path)
        else:
            self.workbook_path.parent.mkdir(parents=True, exist_ok=True)
            wb = Workbook()
            # Remove default empty sheet when creating a fresh workbook for named sheets.
            if wb.active and wb.active.max_row == 1 and wb.active["A1"].value is None:
                wb.remove(wb.active)

        try:
            if source not in wb.sheetnames:
                ws = wb.create_sheet(title=source)
                headers = list(record.keys())
                ws.append(headers)
            else:
                ws = wb[source]
                headers = [str(cell.value).strip() for cell in ws[1]]
            ws.append([record.get(col, "") for col in headers])
            wb.save(self.workbook_path)
        finally:
            wb.close()

    def close(self) -> None:
        """No persistent handle held for openpyxl reads."""
        self._loaded = False
