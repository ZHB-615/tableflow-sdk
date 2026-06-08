from tableflow_sdk import TableFlow


def summarize_table(path: str) -> dict:
    table = TableFlow.read(path)
    return {"rows": table.row_count, "columns": table.columns, "schema": table.schema()}
