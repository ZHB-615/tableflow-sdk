from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from openpyxl import Workbook, load_workbook


def infer_value(value: str) -> Any:
    if value == "":
        return None
    try:
        if value.strip() == str(int(value)):
            return int(value)
    except (ValueError, TypeError):
        pass
    try:
        return float(value)
    except (ValueError, TypeError):
        return value


def infer_type(values: Iterable[Any]) -> str:
    seen = [value for value in values if value is not None]
    if not seen:
        return "empty"
    if all(isinstance(value, bool) for value in seen):
        return "boolean"
    if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in seen):
        return "number"
    return "text"


class Table:
    def __init__(self, rows: Iterable[dict[str, Any]] | None = None, columns: Iterable[str] | None = None):
        self.rows = [dict(row) for row in (rows or [])]
        if columns is None:
            ordered: list[str] = []
            for row in self.rows:
                for key in row:
                    if key not in ordered:
                        ordered.append(key)
            self.columns = ordered
        else:
            self.columns = list(columns)

    @property
    def row_count(self) -> int:
        return len(self.rows)

    def schema(self) -> dict[str, str]:
        return {column: infer_type(row.get(column) for row in self.rows) for column in self.columns}

    def select(self, *columns: str) -> "Table":
        selected = list(columns)
        return Table([{column: row.get(column) for column in selected} for row in self.rows], selected)

    def filter(self, column: str, equals: Any = None, contains: str | None = None) -> "Table":
        def matches(row: dict[str, Any]) -> bool:
            value = row.get(column)
            if contains is not None:
                return contains in str(value or "")
            return value == equals

        return Table([row for row in self.rows if matches(row)], self.columns)

    def rename(self, mapping: dict[str, str]) -> "Table":
        next_columns = [mapping.get(column, column) for column in self.columns]
        next_rows = []
        for row in self.rows:
            next_rows.append({mapping.get(key, key): value for key, value in row.items()})
        return Table(next_rows, next_columns)

    def to_csv(self, path: str | Path) -> None:
        path = Path(path)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.columns)
            writer.writeheader()
            writer.writerows(self.rows)

    def to_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.rows, ensure_ascii=False, indent=2), encoding="utf-8")

    def to_excel(self, path: str | Path) -> None:
        wb = Workbook()
        ws = wb.active
        ws.append(self.columns)
        for row in self.rows:
            ws.append([row.get(column) for column in self.columns])
        wb.save(path)


class TableFlow:
    @staticmethod
    def from_rows(rows: Iterable[dict[str, Any]], columns: Iterable[str] | None = None) -> Table:
        return Table(rows, columns)

    @staticmethod
    def read(path_or_source: str | Path, **options: Any) -> Table:
        path = Path(path_or_source)
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return read_csv(path)
        if suffix in {".xlsx", ".xlsm"}:
            return read_excel(path)
        if suffix == ".json":
            return read_json(path)
        if suffix in {".sqlite", ".sqlite3", ".db"}:
            table_name = options.get("table")
            if not table_name:
                raise ValueError("SQLite reads require table='table_name'")
            return read_sqlite(path, table_name)
        raise ValueError(f"Unsupported source type: {suffix or path}")

    @staticmethod
    def from_feishu_bitable(**kwargs: Any) -> Table:
        from tableflow_sdk.connectors.feishu import FeishuClient

        client = FeishuClient.from_env(
            app_id=kwargs.pop("app_id", None),
            app_secret=kwargs.pop("app_secret", None),
            session=kwargs.pop("session", None),
            domain=kwargs.pop("domain", "feishu"),
        )
        return client.read_bitable(**kwargs)

    @staticmethod
    def from_feishu_sheet(**kwargs: Any) -> Table:
        from tableflow_sdk.connectors.feishu import FeishuClient

        client = FeishuClient.from_env(
            app_id=kwargs.pop("app_id", None),
            app_secret=kwargs.pop("app_secret", None),
            session=kwargs.pop("session", None),
            domain=kwargs.pop("domain", "feishu"),
        )
        return client.read_sheet(**kwargs)


def read_csv(path: Path) -> Table:
    if not path.read_text(encoding="utf-8"):
        return Table()
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = [{key: infer_value(value) for key, value in row.items()} for row in reader]
        return Table(rows, reader.fieldnames or [])


def read_json(path: Path) -> Table:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("rows", [])
    return Table(raw)


def read_excel(path: Path) -> Table:
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return Table()
        columns = [str(value) if value is not None else "" for value in rows[0]]
        data = []
        for values in rows[1:]:
            data.append({column: values[index] if index < len(values) else None for index, column in enumerate(columns)})
        return Table(data, columns)
    finally:
        wb.close()


def read_sqlite(path: Path, table_name: str) -> Table:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(row) for row in conn.execute(f"select * from {quote_identifier(table_name)}")]
    finally:
        conn.close()
    return Table(rows)


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'
