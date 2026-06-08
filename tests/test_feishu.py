import unittest

from tableflow_sdk import TableFlow
from tableflow_sdk.connectors.feishu import FeishuClient


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("http error")


class FakeSession:
    def __init__(self):
        self.calls = []

    def post(self, url, json=None, timeout=None):
        self.calls.append(("post", url, json))
        return FakeResponse({"code": 0, "tenant_access_token": "tenant-token"})

    def get(self, url, headers=None, params=None, timeout=None):
        self.calls.append(("get", url, params))
        page_token = (params or {}).get("page_token")
        if page_token:
            return FakeResponse({"code": 0, "data": {"items": [{"fields": {"name": "Beta", "amount": 2}}], "has_more": False}})
        return FakeResponse({
            "code": 0,
            "data": {
                "items": [{"fields": {"name": "Alpha", "amount": 1}}],
                "has_more": True,
                "page_token": "next-page",
            },
        })


def test_feishu_bitable_paginates_and_maps_fields():
    session = FakeSession()
    client = FeishuClient(app_id="cli_xxx", app_secret="secret-value", session=session)
    table = client.read_bitable(app_token="app_token_placeholder", table_id="table_placeholder")
    assert table.rows == [{"name": "Alpha", "amount": 1}, {"name": "Beta", "amount": 2}]
    assert len([call for call in session.calls if call[0] == "get"]) == 2


def test_tableflow_feishu_factory_uses_env(monkeypatch):
    session = FakeSession()
    monkeypatch.setenv("FEISHU_APP_ID", "cli_env")
    monkeypatch.setenv("FEISHU_APP_SECRET", "env-secret")
    table = TableFlow.from_feishu_bitable(
        app_token="app_token_placeholder",
        table_id="table_placeholder",
        session=session,
    )
    assert table.row_count == 2


def test_feishu_errors_do_not_leak_secret():
    class FailingSession(FakeSession):
        def post(self, url, json=None, timeout=None):
            return FakeResponse({"code": 999, "msg": "bad secret-value"}, status_code=200)

    client = FeishuClient(app_id="cli_xxx", app_secret="secret-value", session=FailingSession())
    with unittest.TestCase().assertRaises(RuntimeError) as err:
        client.read_bitable(app_token="app_token_placeholder", table_id="table_placeholder")
    assert "secret-value" not in str(err.exception)
