from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tableflow_sdk import TableFlow


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tableflow")
    sub = parser.add_subparsers(required=True)

    inspect_cmd = sub.add_parser("inspect", help="Inspect a data source")
    inspect_cmd.add_argument("source")
    inspect_cmd.add_argument("--table", help="SQLite table name")
    inspect_cmd.set_defaults(func=cmd_inspect)

    convert = sub.add_parser("convert", help="Convert between supported formats")
    convert.add_argument("source")
    convert.add_argument("output")
    convert.add_argument("--table", help="SQLite table name")
    convert.set_defaults(func=cmd_convert)

    select = sub.add_parser("select", help="Select columns from a source")
    select.add_argument("source")
    select.add_argument("--columns", required=True)
    select.add_argument("--out", required=False)
    select.add_argument("--table", help="SQLite table name")
    select.set_defaults(func=cmd_select)

    feishu = sub.add_parser("feishu", help="Feishu/Lark connectors")
    feishu_sub = feishu.add_subparsers(required=True)
    pull = feishu_sub.add_parser("pull", help="Pull a Feishu bitable to a local file")
    pull.add_argument("--app-token", required=True)
    pull.add_argument("--table-id", required=True)
    pull.add_argument("--out", required=True)
    pull.set_defaults(func=cmd_feishu_pull)
    return parser


def cmd_inspect(args: argparse.Namespace) -> None:
    table = TableFlow.read(args.source, table=args.table)
    print(f"rows: {table.row_count}")
    print("columns:")
    schema = table.schema()
    for column in table.columns:
        print(f"- {column}: {schema[column]}")


def cmd_convert(args: argparse.Namespace) -> None:
    table = TableFlow.read(args.source, table=args.table)
    write_table(table, args.output)


def cmd_select(args: argparse.Namespace) -> None:
    table = TableFlow.read(args.source, table=args.table)
    selected = table.select(*[column.strip() for column in args.columns.split(",") if column.strip()])
    if args.out:
        write_table(selected, args.out)
    else:
        selected.to_csv(sys.stdout)  # type: ignore[arg-type]


def cmd_feishu_pull(args: argparse.Namespace) -> None:
    table = TableFlow.from_feishu_bitable(app_token=args.app_token, table_id=args.table_id)
    write_table(table, args.out)


def write_table(table, output: str) -> None:
    suffix = Path(output).suffix.lower()
    if suffix == ".csv":
        table.to_csv(output)
    elif suffix == ".json":
        table.to_json(output)
    elif suffix in {".xlsx", ".xlsm"}:
        table.to_excel(output)
    else:
        raise ValueError(f"Unsupported output type: {suffix or output}")


if __name__ == "__main__":
    raise SystemExit(main())
