import json
import sqlite3

from openpyxl import Workbook

from tableflow_sdk import TableFlow


def test_csv_json_excel_sqlite_roundtrip(tmp_path):
    csv_path = tmp_path / "orders.csv"
    csv_path.write_text("订单,amount,status\nA-001,12.5,open\nA-002,7,closed\n", encoding="utf-8")

    table = TableFlow.read(csv_path)
    assert table.row_count == 2
    assert table.columns == ["订单", "amount", "status"]
    assert table.schema()["amount"] == "number"

    selected = table.select("订单", "amount").rename({"订单": "order_id"})
    json_path = tmp_path / "orders.json"
    selected.to_json(json_path)
    assert json.loads(json_path.read_text(encoding="utf-8")) == [
        {"order_id": "A-001", "amount": 12.5},
        {"order_id": "A-002", "amount": 7},
    ]

    wb = Workbook()
    ws = wb.active
    ws.append(["name", "score"])
    ws.append(["Alice", 90])
    xlsx_path = tmp_path / "scores.xlsx"
    wb.save(xlsx_path)
    assert TableFlow.read(xlsx_path).rows == [{"name": "Alice", "score": 90}]

    sqlite_path = tmp_path / "demo.sqlite"
    conn = sqlite3.connect(sqlite_path)
    conn.execute("create table users (id integer, name text)")
    conn.execute("insert into users values (1, 'Demo User')")
    conn.commit()
    conn.close()
    assert TableFlow.read(sqlite_path, table="users").rows == [{"id": 1, "name": "Demo User"}]


def test_empty_and_missing_columns(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    table = TableFlow.read(empty)
    assert table.row_count == 0
    assert table.columns == []

    source = TableFlow.from_rows([{"a": 1}])
    assert source.select("a", "missing").rows == [{"a": 1, "missing": None}]
