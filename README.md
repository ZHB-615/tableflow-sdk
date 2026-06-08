# tableflow-sdk

`tableflow-sdk` is a privacy-safe Python SDK and CLI for working with data from local files and Feishu/Lark tables. It is inspired by the Hermes datable workflow and is packaged as a clean open-source toolkit without personal configs, tokens, local paths, or private runtime data.

## Features

- Read CSV, Excel, JSON, and SQLite tables through one API.
- Pull Feishu/Lark Bitable and Sheet data with environment-based credentials.
- Infer lightweight schemas for mixed text, numeric, boolean, and empty columns.
- Select, filter, rename, and export tables to CSV, Excel, or JSON.
- Use the `tableflow` CLI for quick inspection and conversion.
- Reuse the SDK from agent skills without binding to a private Hermes setup.

## Install

```bash
pip install -e .
```

For development:

```bash
python tests/run_tests.py
```

## Python API

```python
from tableflow_sdk import TableFlow

table = TableFlow.read("examples/orders.csv")
open_orders = table.filter("status", equals="open")
open_orders.select("order_id", "amount").to_json("open-orders.json")
```

## CLI

```bash
tableflow inspect examples/orders.csv
tableflow convert examples/orders.csv examples/orders.json
tableflow select examples/orders.csv --columns order_id,amount,status --out selected.csv
```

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

The SDK redacts app secrets and access tokens from raised Feishu errors.

## Skill Integration

```python
from tableflow_sdk.skills.skill_example import summarize_table

summary = summarize_table("examples/orders.csv")
```

## Repository Safety

- Do not commit `.env`, access tokens, Feishu table URLs, or local Hermes config.
- Example data is synthetic and contains no private user records.
- `.gitignore` excludes virtual environments, caches, local databases, and secret files.

## License

MIT
