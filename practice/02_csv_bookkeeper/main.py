"""L1-2 CSV 记账统计器：读流水 CSV，算本月总支出、分类占比、最大三笔。

【需求】
  1. 读 expenses.csv，列为：日期,分类,金额,备注
  2. 输出：本月（可用 --month 指定）的合计、各分类金额与占比、金额最大的三笔
  3. 金额必须用 Decimal，不能用 float（0.1 + 0.2 != 0.3，账目会差几分钱）
  4. 空行、缺列、金额写成「一百块」的脏行 → 跳过并提示，不崩

【验收】
  [ ] 输出的合计能和在 Excel 里手算对上（精确到分）
  [ ] CSV 里故意插一行「2026-11-05,餐饮,abc,测试」，程序跳过后结果不变
  [ ] --month 2026-10 能算出另一个月的数据
  [ ] 全部分类占比加起来等于 100.0%（不是 99.9% 或 100.1%）

【运行】
  cd /d D:/代码/practice/02_csv_bookkeeper
  python main.py
  python main.py --month 2026-10

【这一关真正在练什么】
  用对数据类型。钱、库存、分数这类「不能有误差」的量，永远用 Decimal。
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

DEFAULT_CSV = Path(__file__).with_name("expenses.csv")
REQUIRED_COLUMNS = {"日期", "分类", "金额", "备注"}


def parse_amount(text: str) -> Decimal:
    """把字符串金额转成 Decimal。

    Args:
        text: 原始文本，允许带千分位逗号。

    Returns:
        金额。

    Raises:
        ValueError: 文本不是合法数字。
    """
    cleaned = text.strip().replace(",", "").replace("¥", "")
    if not cleaned:
        raise ValueError("金额为空")
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"金额 {text!r} 不是数字") from exc


def load_records(path: Path, month: str) -> tuple[list[tuple[str, str, Decimal, str]], list[str]]:
    """读取并筛选指定月份的记录。

    Args:
        path: CSV 路径。
        month: 形如 2026-11 的月份。

    Returns:
        (记录列表 [(日期, 分类, 金额, 备注)], 问题行说明列表)。

    Raises:
        FileNotFoundError: CSV 不存在。
        ValueError: 缺少必需列。
    """
    records: list[tuple[str, str, Decimal, str]] = []
    problems: list[str] = []

    # utf-8-sig：Excel 另存的 CSV 常带 BOM，用 utf-8 读会让第一列表头变成 \ufeff日期
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - header
        if missing:
            raise ValueError(f"CSV 缺少列：{'、'.join(sorted(missing))}")

        for lineno, row in enumerate(reader, start=2):  # 2 = 跳过表头
            day = (row.get("日期") or "").strip()
            category = (row.get("分类") or "").strip() or "未分类"
            amount_text = (row.get("金额") or "").strip()

            if not day and not amount_text:
                continue  # 整行空白，静默跳过

            if not day.startswith(month):
                continue  # 不是本月，正常跳过，不算问题

            try:
                amount = parse_amount(amount_text)
            except ValueError as exc:
                problems.append(f"第 {lineno} 行：{exc}，已跳过")
                continue

            records.append((day, category, amount, (row.get("备注") or "").strip()))

    return records, problems


def summarize(records: list[tuple[str, str, Decimal, str]], month: str) -> None:
    """打印统计结果。

    Args:
        records: load_records 返回的记录。
        month: 月份，用于输出标题。

    Returns:
        None
    """
    if not records:
        print(f"{month} 没有任何记录")
        return

    total = sum((r[2] for r in records), start=Decimal("0"))

    by_category: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    for _, category, amount, _ in records:
        by_category[category] += amount

    print(f"===== {month} 支出汇总 =====")
    print(f"合计：{total:.2f} 元，共 {len(records)} 笔\n")

    print("按分类：")
    # 按金额从大到小
    for category, amount in sorted(by_category.items(), key=lambda kv: kv[1], reverse=True):
        # 占比用 total 做分母；total 为 0 时避免除零
        ratio = (amount / total * 100) if total else Decimal("0")
        print(f"  {category:<6} {amount:>10.2f} 元   {ratio:>5.1f}%")

    print("\n最大三笔：")
    for day, category, amount, note in sorted(records, key=lambda r: r[2], reverse=True)[:3]:
        tail = f"（{note}）" if note else ""
        print(f"  {day}  {category:<6} {amount:>10.2f} 元{tail}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="按月份统计 CSV 记账流水")
    parser.add_argument("--file", default=str(DEFAULT_CSV), help="CSV 路径")
    parser.add_argument("--month", default=date.today().strftime("%Y-%m"), help="月份，如 2026-11")
    args = parser.parse_args(argv)

    if len(args.month) != 7 or args.month[4] != "-" or not args.month.replace("-", "").isdigit():
        print(f"月份格式不对：{args.month}，应为 2026-11 这种格式")
        return 1

    path = Path(args.file)
    if not path.exists():
        print(f"找不到 {path}")
        return 1

    try:
        records, problems = load_records(path, args.month)
    except (OSError, ValueError) as exc:
        print(f"读取失败：{exc}")
        return 1

    for msg in problems:
        print(f"[跳过] {msg}")

    summarize(records, args.month)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
