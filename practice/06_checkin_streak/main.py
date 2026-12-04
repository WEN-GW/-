"""L3-2 学习打卡系统：算连续天数（streak），这是最容易算错的地方。

【需求】
  命令：
    checkin [--date 2026-11-20] [--note 内容]   打卡（同一天重复打卡只算一次）
    status                                      看总天数、当前连续、最长连续、最近 7 天
    export [--out checkins.csv]                 导出全部记录

【连续天数的判定规则（必须先想清楚，再写代码）】
  1. 今天打过卡            → 从今天往前数连续
  2. 今天没打，昨天打了    → 从昨天往前数（今天还没打卡，不算断）
  3. 今天没打，昨天也没打  → 连续天数为 0（已断）
  4. 一条记录都没有        → 0
  5. 同一天打了两次        → 只算一天（数据库用日期做主键实现）

【验收】
  [ ] 手写 5 种情况各测一遍（--date 可以补打卡，专门给你造数据用）
  [ ] 第 3 种情况输出必须是 0，不是 1
  [ ] 同一天连续 checkin 两次，status 里总天数只 +1
  [ ] export 出来的 CSV 用 Excel 打开不乱码

【运行】
  cd /d D:/代码/practice/06_checkin_streak
  python main.py checkin --note 学字典
  python main.py status
  python main.py export

【这一关真正在练什么】
  把「人话规则」翻译成边界条件。规则里的每一句话，
  在代码里都是一个 if，而新手最常漏掉的就是 else 分支。
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("checkin.db")


def connect() -> sqlite3.Connection:
    """打开数据库并建表。

    Returns:
        sqlite3 连接。

    Raises:
        sqlite3.Error: 打开失败。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # day 用主键：天然保证同一天只有一条，重复打卡变成一次 UPDATE 而不是插两条
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS checkins (
            day  TEXT PRIMARY KEY,
            note TEXT NOT NULL DEFAULT ''
        )
        """
    )
    conn.commit()
    return conn


def current_streak(days: set[date], today: date) -> int:
    """计算当前连续打卡天数。

    规则见文件头部说明。单独抽成函数，是为了能被测试直接调用
    （不能测的函数，等于没验证过的函数）。

    Args:
        days: 已打卡的日期集合。
        today: 以哪天为「今天」来算（方便测试）。

    Returns:
        连续天数，可能为 0。
    """
    if today in days:
        cursor = today
    elif today - timedelta(days=1) in days:
        cursor = today - timedelta(days=1)
    else:
        return 0  # 今天和昨天都没打，已经断了

    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak(days: set[date]) -> int:
    """计算历史最长连续天数。

    Args:
        days: 已打卡的日期集合。

    Returns:
        最长连续天数。
    """
    if not days:
        return 0

    ordered = sorted(days)
    best = run = 1
    for prev, cur in zip(ordered, ordered[1:]):
        run = run + 1 if cur - prev == timedelta(days=1) else 1
        best = max(best, run)
    return best


def parse_date(text: str) -> date:
    """校验日期字符串。

    Args:
        text: YYYY-MM-DD。

    Returns:
        date 对象。

    Raises:
        ValueError: 格式不对。
    """
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"日期格式不对：{text!r}，应该像 2026-11-20") from exc


def load_days(conn: sqlite3.Connection) -> set[date]:
    """读出全部打卡日期。

    Args:
        conn: 数据库连接。

    Returns:
        日期集合。
    """
    return {date.fromisoformat(row["day"]) for row in conn.execute("SELECT day FROM checkins")}


def cmd_checkin(args: argparse.Namespace) -> int:
    day = parse_date(args.date)

    with connect() as conn:
        existed = conn.execute("SELECT 1 FROM checkins WHERE day = ?", (day.isoformat(),)).fetchone()
        if existed and not args.note:
            print(f"{day} 已经打过卡了（同一天只算一次）")
            return 0

        conn.execute(
            "INSERT INTO checkins (day, note) VALUES (?, ?) "
            "ON CONFLICT(day) DO UPDATE SET note = excluded.note",
            (day.isoformat(), args.note.strip()),
        )
        conn.commit()
        days = load_days(conn)

    print(f"{day} 打卡成功" + ("（已更新备注）" if existed else ""))
    print(f"当前连续 {current_streak(days, date.today())} 天")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    with connect() as conn:
        days = load_days(conn)

    today = date.today()
    if not days:
        print("还没有任何打卡记录，先运行：python main.py checkin")
        return 0

    print("===== 打卡状态 =====")
    print(f"总打卡天数：{len(days)}")
    print(f"当前连续 ：{current_streak(days, today)} 天")
    print(f"历史最长 ：{longest_streak(days)} 天")
    if today not in days:
        print("提示：今天还没打卡" + ("（昨天打了，连续还没断）" if today - timedelta(days=1) in days else ""))

    print("\n最近 7 天：")
    marks = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        marks.append(f"{d.strftime('%m-%d')} {'■' if d in days else '□'}")
    print("  " + "  ".join(marks))
    print("  ■ 已打卡   □ 未打卡")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    out = Path(args.out)
    with connect() as conn:
        rows = conn.execute("SELECT day, note FROM checkins ORDER BY day").fetchall()

    if not rows:
        print("没有记录可导出")
        return 1

    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["日期", "备注"])
        writer.writerows([(r["day"], r["note"]) for r in rows])

    print(f"已导出 {len(rows)} 条到 {out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="checkin", description="学习打卡")
    sub = parser.add_subparsers(dest="command", required=True)

    p_in = sub.add_parser("checkin", help="打卡")
    p_in.add_argument("--date", default=date.today().isoformat(), help="日期，默认今天")
    p_in.add_argument("--note", default="", help="今天学了什么")
    p_in.set_defaults(func=cmd_checkin)

    p_status = sub.add_parser("status", help="查看状态")
    p_status.set_defaults(func=cmd_status)

    p_export = sub.add_parser("export", help="导出 CSV")
    p_export.add_argument("--out", default="checkins.csv", help="输出路径")
    p_export.set_defaults(func=cmd_export)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"错误：{exc}")
        return 1
    except sqlite3.Error as exc:
        print(f"数据库出错：{exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
