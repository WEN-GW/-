"""数据访问层：所有 SQL 都在这个文件里。"""

import sqlite3
from datetime import datetime

from .db import get_conn


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def list_menu() -> list[dict]:
    """返回全部分类，每个分类下挂着它的菜品。"""
    with get_conn() as conn:
        cats = conn.execute(
            "SELECT id, name_zh, name_en FROM categories ORDER BY sort_order, id"
        ).fetchall()
        items = conn.execute(
            """SELECT id, category_id, name_zh, name_en, price_cents, is_available
               FROM items ORDER BY sort_order, id"""
        ).fetchall()

    grouped: dict[int, list[dict]] = {}
    for it in items:
        grouped.setdefault(it["category_id"], []).append(dict(it))

    return [
        {
            "id": c["id"],
            "name_zh": c["name_zh"],
            "name_en": c["name_en"],
            "items": grouped.get(c["id"], []),
        }
        for c in cats
    ]


def get_items_by_ids(ids: list[int]) -> dict[int, dict]:
    """批量取菜品，返回 {id: 菜品}，用于下单时核对真实价格。"""
    if not ids:
        return {}
    placeholders = ",".join("?" * len(ids))
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT id, name_zh, name_en, price_cents, is_available FROM items WHERE id IN ({placeholders})",
            ids,
        ).fetchall()
    return {r["id"]: dict(r) for r in rows}


def next_token_no(conn: sqlite3.Connection) -> tuple[str, str]:
    """取当天的序号。UPSERT + RETURNING 是原子操作，并发下单不会重号。"""
    day = _today()
    row = conn.execute(
        """INSERT INTO counters (day, seq) VALUES (?, 1)
           ON CONFLICT(day) DO UPDATE SET seq = seq + 1
           RETURNING seq""",
        (day,),
    ).fetchone()
    return day, row["seq"]


def create_order(
    *,
    channel: str,
    payment_method: str,
    note: str,
    subtotal_cents: int,
    service_charge_cents: int,
    total_cents: int,
    lines: list[dict],
) -> dict:
    """写入订单头和明细，同一事务内完成。"""
    now = _now()
    with get_conn() as conn:
        day, seq = next_token_no(conn)
        order_no = f"HK{day.replace('-', '')}-{seq:04d}"
        token_no = f"A{seq:03d}"

        cur = conn.execute(
            """INSERT INTO orders
               (order_no, token_no, channel, status, payment_method, note,
                subtotal_cents, service_charge_cents, total_cents, created_at, updated_at)
               VALUES (?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?)""",
            (order_no, token_no, channel, payment_method, note,
             subtotal_cents, service_charge_cents, total_cents, now, now),
        )
        order_id = cur.lastrowid

        conn.executemany(
            """INSERT INTO order_items
               (order_id, item_id, name_snapshot, unit_price_cents, qty, line_total_cents)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (order_id, ln["item_id"], ln["name_snapshot"], ln["unit_price_cents"],
                 ln["qty"], ln["line_total_cents"])
                for ln in lines
            ],
        )

    return get_order(order_id)


def get_order(order_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            return None
        items = conn.execute(
            """SELECT name_snapshot, unit_price_cents, qty, line_total_cents
               FROM order_items WHERE order_id = ? ORDER BY id""",
            (order_id,),
        ).fetchall()

    order = dict(row)
    order["items"] = [dict(i) for i in items]
    return order


def list_orders(statuses: list[str], limit: int = 100) -> list[dict]:
    """按状态筛选订单，最新在前。"""
    placeholders = ",".join("?" * len(statuses))
    with get_conn() as conn:
        rows = conn.execute(
            f"""SELECT * FROM orders WHERE status IN ({placeholders})
                ORDER BY id DESC LIMIT ?""",
            [*statuses, limit],
        ).fetchall()
        # 一次取出所有明细，避免每单再查一次
        ids = [r["id"] for r in rows]
        items_map: dict[int, list[dict]] = {}
        if ids:
            ph = ",".join("?" * len(ids))
            for it in conn.execute(
                f"""SELECT order_id, name_snapshot, unit_price_cents, qty, line_total_cents
                    FROM order_items WHERE order_id IN ({ph}) ORDER BY id""",
                ids,
            ).fetchall():
                items_map.setdefault(it["order_id"], []).append(dict(it))

    result = []
    for r in rows:
        o = dict(r)
        o["items"] = items_map.get(o["id"], [])
        result.append(o)
    return result


def update_status(order_id: int, status: str) -> bool:
    """返回 False 表示订单不存在。"""
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now(), order_id),
        )
        return cur.rowcount > 0


def get_status(order_id: int) -> str | None:
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
    return row["status"] if row else None
