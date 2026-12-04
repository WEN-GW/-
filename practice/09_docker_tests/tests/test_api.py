"""接口测试：不启动服务器，直接在进程内发请求。

为什么这么写：启动 uvicorn 再发真实 HTTP 请求慢且难清理，
TestClient 内部走同样的 ASGI 流程，但快得多。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import RECORDS, app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_records() -> None:
    """每个测试前清空内存数据，保证测试之间互不影响。"""
    RECORDS.clear()


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_add_and_list() -> None:
    resp = client.post(
        "/records",
        json={"day": "2026-11-20", "category": "餐饮", "amount": "28.5", "note": "午饭"},
    )
    assert resp.status_code == 201
    assert resp.json()["amount"] == "28.50"

    listing = client.get("/records").json()
    assert listing["count"] == 1
    assert listing["records"][0]["category"] == "餐饮"


def test_add_invalid_amount_returns_400() -> None:
    resp = client.post("/records", json={"day": "2026-11-20", "amount": "abc"})
    assert resp.status_code == 400
    assert "金额" in resp.json()["detail"]


def test_add_invalid_date_returns_400() -> None:
    resp = client.post("/records", json={"day": "2026-13-40", "amount": "10"})
    assert resp.status_code == 400


def test_list_filter_by_month() -> None:
    client.post("/records", json={"day": "2026-11-20", "amount": "10"})
    client.post("/records", json={"day": "2026-10-20", "amount": "20"})

    nov = client.get("/records", params={"month": "2026-11"}).json()
    assert nov["count"] == 1

    bad = client.get("/records", params={"month": "2026-13"})
    assert bad.status_code == 400
