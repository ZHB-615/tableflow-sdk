# tableflow-sdk

`tableflow-sdk` is a privacy-safe Python SDK and CLI for turning heterogeneous tables into one programmable data layer. It is designed for agents, automation scripts, internal tools, and data workflows that need to read, inspect, reshape, and export tabular data from local files and Feishu/Lark workspaces without carrying private runtime state into source control.

The SDK is inspired by the Hermes datable workflow: table data should be easy for both humans and agents to inspect, normalize, route, transform, and reuse. Instead of locking logic to one spreadsheet vendor or one file format, `tableflow-sdk` provides a small but extensible table kernel with connectors around it.

It is packaged as a clean open-source toolkit without personal configs, tokens, local paths, private table URLs, or runtime databases.

## Features

- **Unified table model** - CSV files, Excel workbooks, JSON arrays, SQLite tables, Feishu Sheets, and Feishu Bitable records all become the same `Table` object.
- **Format-aware ingestion** - The reader detects common local formats by suffix and preserves column order, Chinese field names, empty values, and mixed numeric/text columns.
- **Schema introspection** - `table.schema()` infers lightweight column types (`number`, `boolean`, `text`, `empty`) so agents and scripts can understand a dataset before acting.
- **Composable transformations** - Select columns, filter rows, rename fields, and export results without binding logic to a specific source connector.
- **Multi-target export** - Write transformed tables back to CSV, Excel, or JSON for downstream tools, reports, scripts, and agent handoffs.
- **Feishu/Lark connector layer** - Pull Bitable records with pagination and flatten record fields into ordinary table rows; read Feishu Sheet ranges through the same interface.
- **CLI-first operations** - Inspect, convert, select, and pull Feishu tables directly from a terminal with `tableflow`.
- **Agent/skill ready** - The SDK is structured so a skill can summarize a table, inspect its schema, select relevant columns, and pass structured data to another tool.
- **Privacy by design** - Secrets are read from environment variables or explicit parameters, and Feishu errors redact app secrets and access tokens.

## Why It Is Useful

Many automation systems fail at the same boundary: data is spread across files, spreadsheets, local databases, and SaaS tables, each with different access patterns and row shapes. `tableflow-sdk` gives those sources a common operational surface:

```text
CSV / Excel / JSON / SQLite / Feishu Sheet / Feishu Bitable
              ↓
        TableFlow connectors
              ↓
       Table(rows, columns, schema)
              ↓
 select / filter / rename / export / skill handoff
```

This makes it practical to build workflows such as:

- Pull a Feishu Bitable, select operational fields, and export a clean CSV.
- Convert Excel reports into JSON for an agent or API pipeline.
- Inspect SQLite tables before handing selected rows to an automation skill.
- Normalize Chinese and English table headers without losing original column order.
- Keep private credentials out of notebooks, scripts, prompts, and public repositories.

## Capability Matrix

| Source | Read | Schema | Transform | Export | Notes |
| --- | --- | --- | --- | --- | --- |
| CSV | yes | yes | yes | CSV / Excel / JSON | UTF-8 text, numeric coercion, empty value handling |
| Excel `.xlsx/.xlsm` | yes | yes | yes | CSV / Excel / JSON | Reads the active worksheet with computed cell values |
| JSON | yes | yes | yes | CSV / Excel / JSON | Supports arrays and `{ "rows": [...] }` objects |
| SQLite `.db/.sqlite` | yes | yes | yes | CSV / Excel / JSON | Requires explicit `table=` for safe table selection |
| Feishu Bitable | yes | yes | yes | CSV / Excel / JSON | Uses tenant token auth, pagination, field flattening |
| Feishu Sheet | yes | yes | yes | CSV / Excel / JSON | Reads a specified spreadsheet range |

## Install

```bash
pip install -e .
```

For development:

```bash
python tests/run_tests.py
```

## Python API

One API works across supported sources:

```python
from tableflow_sdk import TableFlow

table = TableFlow.read("examples/orders.csv")
open_orders = table.filter("status", equals="open")
open_orders.select("order_id", "amount").to_json("open-orders.json")
```

The same transformation code can be reused for Excel, JSON, SQLite, or Feishu-backed tables:

```python
from tableflow_sdk import TableFlow

table = TableFlow.read("report.xlsx")
summary = table.select("department", "owner", "amount").rename({
    "owner": "responsible_person",
})
summary.to_csv("normalized-report.csv")
```

SQLite tables are read explicitly:

```python
table = TableFlow.read("warehouse.sqlite", table="orders")
```

## CLI

```bash
tableflow inspect examples/orders.csv
tableflow convert examples/orders.csv examples/orders.json
tableflow select examples/orders.csv --columns order_id,amount,status --out selected.csv
```

`inspect` produces a compact machine-readable mental model for the dataset: row count, column names, and inferred types. That is useful before wiring an unknown table into an automation flow.

## Feishu/Lark

Credentials are read from environment variables by default:

```bash
set FEISHU_APP_ID=your-feishu-app-id
set FEISHU_APP_SECRET=your-feishu-app-secret
set FEISHU_APP_TOKEN=your-feishu-app-token
set FEISHU_TABLE_ID=your-feishu-table-id
```

Pull a Bitable table:

```bash
tableflow feishu pull --app-token %FEISHU_APP_TOKEN% --table-id %FEISHU_TABLE_ID% --out feishu-data.csv
```

Python:

```python
from tableflow_sdk import TableFlow

table = TableFlow.from_feishu_bitable(
    app_token="your-feishu-app-token",
    table_id="your-feishu-table-id",
)
```

Feishu Sheet ranges use the same data model:

```python
table = TableFlow.from_feishu_sheet(
    spreadsheet_token="your-feishu-spreadsheet-token",
    range_name="Sheet1!A1:D100",
)
```

The SDK redacts app secrets and access tokens from raised Feishu errors.

## Internal Model

The central abstraction is intentionally small:

- `Table.rows`: a list of dictionaries.
- `Table.columns`: ordered field names.
- `Table.schema()`: inferred lightweight types.
- `Table.select(...)`: column projection with `None` for missing fields.
- `Table.filter(...)`: equality or substring filtering.
- `Table.rename(...)`: field normalization.
- `Table.to_csv(...)`, `Table.to_excel(...)`, `Table.to_json(...)`: deterministic exports.

Keeping the kernel small makes connector behavior predictable and makes it easy to add new sources later without changing downstream transformation code.

## Skill Integration

```python
from tableflow_sdk.skills.skill_example import summarize_table

summary = summarize_table("examples/orders.csv")
```

This pattern lets an agent inspect an unknown table first, decide which columns matter, and then run a second operation with explicit structure instead of guessing from raw files.

## Repository Safety

- Do not commit `.env`, access tokens, Feishu table URLs, or local Hermes config.
- Example data is synthetic and contains no private user records.
- `.gitignore` excludes virtual environments, caches, local databases, and secret files.
- Public examples use placeholders such as `FEISHU_APP_ID`, `FEISHU_APP_SECRET`, `FEISHU_APP_TOKEN`, and `FEISHU_TABLE_ID`.

## Roadmap

- Additional row operations such as joins, grouping, sorting, and deduplication.
- Stronger type inference for dates, currencies, percentages, and nested fields.
- Streaming readers for larger CSV and spreadsheet workflows.
- More connector packages while keeping the core table kernel stable.

## License

MIT
