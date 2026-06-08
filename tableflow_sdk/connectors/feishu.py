from __future__ import annotations

import os
from typing import Any

import requests

from tableflow_sdk.core.table import Table


class FeishuClient:
    def __init__(self, app_id: str, app_secret: str, session: Any = None, domain: str = "feishu"):
        if not app_id or not app_secret:
            raise ValueError("Feishu app_id and app_secret are required")
        self.app_id = app_id
        self.app_secret = app_secret
        self.session = session or requests.Session()
        self.base_url = "https://open.larksuite.com" if domain == "lark" else "https://open.feishu.cn"
        self._tenant_token: str | None = None

    @classmethod
    def from_env(
        cls,
        app_id: str | None = None,
        app_secret: str | None = None,
        session: Any = None,
        domain: str = "feishu",
    ) -> "FeishuClient":
        return cls(
            app_id=app_id or os.getenv("FEISHU_APP_ID", ""),
            app_secret=app_secret or os.getenv("FEISHU_APP_SECRET", ""),
            session=session,
            domain=domain,
        )

    def tenant_token(self) -> str:
        if self._tenant_token:
            return self._tenant_token
        response = self.session.post(
            f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal",
            json={"app_id": self.app_id, "app_secret": self.app_secret},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") not in (0, None) or not payload.get("tenant_access_token"):
            raise RuntimeError(f"Feishu token request failed: {redact(payload, self.app_secret)}")
        self._tenant_token = payload["tenant_access_token"]
        return self._tenant_token

    def read_bitable(self, app_token: str, table_id: str, view_id: str | None = None, page_size: int = 500) -> Table:
        rows: list[dict[str, Any]] = []
        page_token: str | None = None
        while True:
            params: dict[str, Any] = {"page_size": page_size}
            if page_token:
                params["page_token"] = page_token
            if view_id:
                params["view_id"] = view_id
            payload = self._get_json(
                f"{self.base_url}/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records",
                params=params,
            )
            data = payload.get("data", {})
            for item in data.get("items", []):
                rows.append(dict(item.get("fields", {})))
            if not data.get("has_more"):
                break
            page_token = data.get("page_token")
            if not page_token:
                break
        return Table(rows)

    def read_sheet(self, spreadsheet_token: str, range_name: str) -> Table:
        payload = self._get_json(
            f"{self.base_url}/open-apis/sheets/v2/spreadsheets/{spreadsheet_token}/values/{range_name}",
            params={},
        )
        values = payload.get("data", {}).get("valueRange", {}).get("values", [])
        if not values:
            return Table()
        columns = [str(value) for value in values[0]]
        return Table([{column: row[index] if index < len(row) else None for index, column in enumerate(columns)} for row in values[1:]], columns)

    def _get_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        response = self.session.get(
            url,
            headers={"Authorization": f"Bearer {self.tenant_token()}"},
            params=params,
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") not in (0, None):
            raise RuntimeError(f"Feishu request failed: {redact(payload, self.app_secret, self._tenant_token)}")
        return payload


def redact(value: Any, *secrets: str | None) -> Any:
    text = str(value)
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return text
