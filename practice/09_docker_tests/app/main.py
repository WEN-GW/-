"""最小可用的记账 API（内存存储），演示「能测试 + 能打包成 Docker 镜像」。

为了突出测试和部署，这里用内存 list 存数据，不引入数据库。
真实项目请把存储换成 SQLite / Postgres，接口形状可以完全不变。
"""

from __future__ import annotations

from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.core import parse_amount, validate_month

app = FastAPI(title="ledger-api", version="1.0.0")

# 进程内存储：容器重启就清空。这是练习用的简化实现。
RECORDS: list[dict] = []
_next_id = 1


class RecordIn(BaseModel):
    """新增记录的请求体。"""

    day: str = Field(default_factory=lambda: date.today().isoformat(), description="YYYY-MM-DD")
    category: str = Field(default="未分类", max_length=20)
    amount: str = Field(description="金额字符串，如 28.5")
    note: str = Field(default="", max_length=200)


@app.get("/health")
def health() -> dict:
    """健康检查：容器编排和监控靠它判断服务是否活着。

    Returns:
        {"status": "ok"}
    """
    return {"status": "ok"}


@app.post("/records", status_code=201)
def add_record(payload: RecordIn) -> dict:
    """新增一条记录。

    Args:
        payload: 请求体。

    Returns:
        新建的记录（含 id）。

    Raises:
        HTTPException: 金额或日期格式不合法（400）。
    """
    global _next_id
    try:
        amount = parse_amount(payload.amount)
        date.fromisoformat(payload.day)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    record = {
        "id": _next_id,
        "day": payload.day,
        "category": payload.category,
        "amount": f"{amount:.2f}",
        "note": payload.note,
    }
    RECORDS.append(record)
    _next_id += 1
    return record


@app.get("/records")
def list_records(month: str | None = None) -> dict:
    """列出记录，可按月份筛选。

    Args:
        month: YYYY-MM，可选。

    Returns:
        含 count 与 records 的字典。

    Raises:
        HTTPException: 月份格式不合法（400）。
    """
    if month:
        try:
            month = validate_month(month)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        rows = [r for r in RECORDS if r["day"].startswith(month)]
    else:
        rows = list(RECORDS)
    return {"count": len(rows), "records": rows}
