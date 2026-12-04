"""L3-1 记账 CLI（SQLite）：数据存到磁盘，关掉再开还在。

【需求】
  命令：
    add   --amount 28.5 [--category 餐饮] [--date 2026-11-20] [--note 午饭]
    list  [--month 2026-11] [--limit 20]
    stat  [--month 2026-11]
    del   --id 3
  要求：
    1. 数据存 SQLite（Python 自带，不用装任何东西）
    2. 金额用 Decimal 校验和显示，数据库里存「分的整数」，不存浮点
    3. 输入 abc 当金额、2026-13 当月份、不存在的 id 删除 → 全部友好提示，不崩

【验收】
  [ ] add 几条后关掉窗口重新打开，list 还能看到数据
  [ ] list --month 2026-11 只出现 11 月的记录
  [ ] python main.py add --amount abc → 提示「金额格式不对」，退出码 1
  [ ] python main.py del --id 999 → 提示「没有这条记录」
  [ ] stat 的合计和手算一致

【运行】
  cd /d D:/代码/practice/05_sqlite_ledger
  python main.py add --amount 28.5 --category 餐饮 --note 午饭
  python main.py list
  python main.py stat
  python main.py del --id 1

【这一关真正在练什么】
  状态。「有状态」和「无状态」是程序的分水岭：
  前面几关跑完就没了，从这关开始，数据要活下去，
  于是你要面对：建表、迁移、并发、误删、事务。
  另外注意本文件把金额存成「分的整数」——因为数据库的浮点数不可靠。
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

DB_PATH = Path(__file__).with_name("ledger.db")


# ---------------------------------------------------------------- 基础设施


def connect() -> sqlite3.Connection:
    """打开数据库并确保表存在。

    Returns:
        已建好表的连接对象。调用方负责 close（本文件用 try/finally）。

    Raises:
        sqlite3.Error: 打开或建表失败。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS records (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            day      TEXT    NOT NULL,
            category TEXT    NOT NULL,
            cents    INTEGER NOT NULL,   -- 金额存「分」，整数没有精度问题
            note     TEXT    NOT NULL DEFAULT ''
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_day ON records(day)")
    conn.commit()
    return conn


# ---------------------------------------------------------------- 校验工具


def parse_amount(text: str) -> Decimal:
    """把命令行金额转成 Decimal 并校验为正数。

    Args:
        text: 用户输入，如 "28.5"、"1,200"、"¥9.9"。

    Returns:
        正数金额。

    Raises:
        ValueError: 不是数字，或不是正数，或超过两位小数。
    """
    cleaned = text.strip().replace(",", "").replace("¥", "").replace("￥", "")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"金额格式不对：{text!r}，应该像 28.5 这样") from exc

    if amount <= 0:
        raise ValueError(f"金额必须大于 0，收到 {text}")
    if -amount.as_tuple().exponent > 2:
        raise ValueError(f"金额最多两位小数，收到 {text}")
    return amount


def to_cents(amount: Decimal) -> int:
    """金额（元）转整数分。

    Args:
        amount: Decimal 金额。

    Returns:
        以分为单位的整数。
    """
    return int((amount * 100).to_integral_value())


def validate_date(text: str) -> str:
    """校验并规范化日期。

    Args:
        text: YYYY-MM-DD 字符串。

    Returns:
        规范化后的日期字符串。

    Raises:
        ValueError: 日期不合法。
    """
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date().isoformat()
    except ValueError as exc:
        raise ValueError(f"日期格式不对：{text!r}，应该像 2026-11-20") from exc


def validate_month(text: str) -> str:
    """校验月份。

    Args:
        text: YYYY-MM 字符串。

    Returns:
        规范化后的月份字符串。

    Raises:
        ValueError: 月份不合法（如 2026-13）。
    """
    text = text.strip()
    try:
        dt = datetime.strptime(text, "%Y-%m")
    except ValueError as exc:
        raise ValueError(f"月份格式不对：{text!r}，应该像 2026-11") from exc
    return dt.strftime("%Y-%m")


# ---------------------------------------------------------------- 业务命令


def cmd_add(args: argparse.Namespace) -> int:
    amount = parse_amount(args.amount)
    day = validate_date(args.date)
    category = args.category.strip() or "未分类"

    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO records (day, category, cents, note) VALUES (?, ?, ?, ?)",
            (day, category, to_cents(amount), args.note.strip()),
        )
        new_id = cur.lastrowid
        conn.commit()

    print(f"已记账 #{new_id}：{day} {category} {amount:.2f} 元 {args.note}".rstrip())
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    month = validate_month(args.month) if args.month else None

    sql = "SELECT id, day, category, cents, note FROM records"
    params: list[object] = []
    if month:
        sql += " WHERE day LIKE ?"
        params.append(f"{month}-%")
    sql += " ORDER BY day DESC, id DESC LIMIT ?"
    params.append(args.limit)

    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()

    if not rows:
        scope = f"{month} 月" if month else "全部"
        print(f"{scope}没有任何记录")
        return 0

    print(f"{'ID':>4}  {'日期':<10}  {'分类':<6}  {'金额':>10}  备注")
    print("-" * 52)
    total = 0
    for row in rows:
        amount = Decimal(row["cents"]) / 100
        total += row["cents"]
        print(f"{row['id']:>4}  {row['day']:<10}  {row['category']:<6}  {amount:>10.2f}  {row['note']}")

    print("-" * 52)
    print(f"以上 {len(rows)} 条合计 {Decimal(total) / 100:.2f} 元")
    return 0


def cmd_stat(args: argparse.Namespace) -> int:
    month = validate_month(args.month) if args.month else date.today().strftime("%Y-%m")

    with connect() as conn:
        rows = conn.execute(
            "SELECT day, category, cents FROM records WHERE day LIKE ?", (f"{month}-%",)
        ).fetchall()

    if not rows:
        print(f"{month} 没有任何记录")
        return 0

    total = sum(r["cents"] for r in rows)
    by_category: dict[str, int] = {}
    days: set[str] = set()
    for r in rows:
        by_category[r["category"]] = by_category.get(r["category"], 0) + r["cents"]
        days.add(r["day"])

    print(f"===== {month} 统计 =====")
    print(f"合计：{Decimal(total) / 100:.2f} 元，共 {len(rows)} 笔，{len(days)} 天")
    print(f"日均（按有记录的天数）：{Decimal(total) / 100 / len(days):.2f} 元")
    print("\n按分类：")
    for category, cents in sorted(by_category.items(), key=lambda kv: kv[1], reverse=True):
        ratio = cents / total * 100 if total else 0
        print(f"  {category:<6} {Decimal(cents) / 100:>10.2f} 元  {ratio:>5.1f}%")
    return 0


def cmd_del(args: argparse.Namespace) -> int:
    with connect() as conn:
        row = conn.execute(
            "SELECT id, day, category, cents FROM records WHERE id = ?", (args.id,)
        ).fetchone()

        if row is None:
            print(f"没有 id={args.id} 这条记录（用 list 看一下现有 id）")
            return 1

        conn.execute("DELETE FROM records WHERE id = ?", (args.id,))
        conn.commit()

    print(f"已删除 #{row['id']}：{row['day']} {row['category']} {Decimal(row['cents']) / 100:.2f} 元")
    return 0


# ---------------------------------------------------------------- 入口


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ledger", description="命令行记账本")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="记一笔")
    p_add.add_argument("--amount", required=True, help="金额，如 28.5")
    p_add.add_argument("--category", default="未分类", help="分类，如 餐饮")
    p_add.add_argument("--date", default=date.today().isoformat(), help="日期，默认今天")
    p_add.add_argument("--note", default="", help="备注")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="列出记录")
    p_list.add_argument("--month", default=None, help="只显示某月，如 2026-11")
    p_list.add_argument("--limit", type=int, default=20, help="最多显示多少条")
    p_list.set_defaults(func=cmd_list)

    p_stat = sub.add_parser("stat", help="统计")
    p_stat.add_argument("--month", default=None, help="某月，默认本月")
    p_stat.set_defaults(func=cmd_stat)

    p_del = sub.add_parser("del", help="按 id 删除")
    p_del.add_argument("--id", type=int, required=True, help="记录 id")
    p_del.set_defaults(func=cmd_del)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        # 所有校验错误都走这里，统一成一行人话，不打印 traceback
        print(f"错误：{exc}")
        return 1
    except sqlite3.Error as exc:
        print(f"数据库出错：{exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
