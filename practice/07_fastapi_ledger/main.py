"""L4-1 把记账本做成网页服务：FastAPI + Jinja2 + SQLite。

【需求】
  1. 打开 http://127.0.0.1:8000/ 能看到记账表格和一个录入表单
  2. 提交表单能新增一条记录，页面立刻刷新显示
  3. http://127.0.0.1:8000/docs 能直接测试所有接口（FastAPI 自带，不用自己写）
  4. 数据存 SQLite，重启服务不丢
  5. 金额输错 → 页面提示「金额格式不对」，不是 500 报错页

【验收】
  [ ] /docs 里 GET /api/records 返回 JSON 数组
  [ ] 页面上新增 3 条，Ctrl+C 停掉服务再启动，3 条还在
  [ ] 金额填 abc 提交，页面出现红色提示，服务没崩
  [ ] 手机连同一个 WiFi 用 http://电脑IP:8000 能打开（uvicorn --host 0.0.0.0）

【运行】
  cd /d D:/代码/practice/07_fastapi_ledger
  python -m venv .venv
  .venv\\Scripts\\activate
  pip install -r requirements.txt
  uvicorn main:app --reload

  然后浏览器打开 http://127.0.0.1:8000

【这一关真正在练什么】
  从「自己用的脚本」变成「别人能用的服务」。
  多出来的东西是：请求/响应、表单校验、模板渲染、
  以及「用户永远会输错」这个假设。
"""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

HERE = Path(__file__).parent
DB_PATH = HERE / "ledger.db"

app = FastAPI(title="我的记账本", version="1.0.0")
templates = Jinja2Templates(directory=str(HERE / "templates"))


def connect() -> sqlite3.Connection:
    """打开数据库并确保表存在。

    Returns:
        sqlite3 连接（row_factory 为 Row，可按列名取值）。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS records (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            day      TEXT    NOT NULL,
            category TEXT    NOT NULL,
            amount   TEXT    NOT NULL,
            note     TEXT    NOT NULL DEFAULT ''
        )
        """
    )
    conn.commit()
    return conn


def fetch_records(month: str | None) -> list[dict[str, str]]:
    """查询记录。

    Args:
        month: YYYY-MM，None 表示全部。

    Returns:
        记录列表，按日期倒序。
    """
    with connect() as conn:
        if month:
            rows = conn.execute(
                "SELECT * FROM records WHERE day LIKE ? ORDER BY day DESC, id DESC",
                (f"{month}-%",),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM records ORDER BY day DESC, id DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/")
def index(request: Request, month: str | None = Query(default=None), error: str | None = Query(default=None)):
    """首页：表格 + 录入表单。

    Args:
        request: FastAPI 注入的请求对象（模板必须）。
        month: 可选月份筛选。
        error: 从表单校验失败跳转回来时带的错误信息。

    Returns:
        渲染后的 HTML。
    """
    records = fetch_records(month)
    total = sum(Decimal(r["amount"]) for r in records) if records else Decimal("0")
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "records": records,
            "total": f"{total:.2f}",
            "month": month or "",
            "today": date.today().isoformat(),
            "error": error,
        },
    )


@app.post("/add")
def add(
    day: str = Form(...),
    category: str = Form("未分类"),
    amount: str = Form(...),
    note: str = Form(""),
):
    """新增一条记录，然后跳回首页。

    Args:
        day: 日期 YYYY-MM-DD。
        category: 分类。
        amount: 金额字符串。
        note: 备注。

    Returns:
        303 重定向响应（Post/Redirect/Get，避免刷新页面重复提交）。
    """
    try:
        value = Decimal(amount.strip().replace(",", ""))
        if value <= 0:
            raise InvalidOperation
    except (InvalidOperation, AttributeError):
        # 校验失败不抛 500，而是带着错误信息跳回首页 —— 用户视角的错误处理
        return RedirectResponse(url="/?error=金额格式不对，应像 28.5", status_code=303)

    with connect() as conn:
        conn.execute(
            "INSERT INTO records (day, category, amount, note) VALUES (?, ?, ?, ?)",
            (day.strip() or date.today().isoformat(), category.strip() or "未分类", f"{value:.2f}", note.strip()),
        )
        conn.commit()

    return RedirectResponse(url="/", status_code=303)


@app.delete("/api/records/{record_id}")
def delete_record(record_id: int):
    """删除一条记录（给 /docs 里测试用）。

    Args:
        record_id: 记录 id。

    Returns:
        操作结果字典。
    """
    with connect() as conn:
        cur = conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
        conn.commit()
    if cur.rowcount == 0:
        return {"ok": False, "message": f"没有 id={record_id} 这条记录"}
    return {"ok": True, "message": f"已删除 #{record_id}"}


@app.get("/api/records")
def api_records(month: str | None = None):
    """JSON 接口：返回记录列表。

    Args:
        month: 可选月份筛选。

    Returns:
        含 records 与 total 的字典。
    """
    records = fetch_records(month)
    total = sum(Decimal(r["amount"]) for r in records) if records else Decimal("0")
    return {"count": len(records), "total": f"{total:.2f}", "records": records}
