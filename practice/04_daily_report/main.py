"""L2-2 每日自动汇报：读学习记录，生成当天日报，并维护一份历史汇总。

【需求】
  1. 读 data/daily_log.csv（日期,学习分钟,内容）
  2. 生成 reports/2026-11-20.txt，里面写当天学了多久、学了什么
  3. 同时把当天的汇总追加/更新到 reports/history.csv
  4. 幂等：同一天重复运行，不能出现两条重复记录（用日期做 key 覆盖）
  5. 当天没有记录 → 提示，而不是生成一个空报告

【验收】
  [ ] 连续运行两次，reports/history.csv 里同一天仍然只有一行
  [ ] --date 2026-11-19 能补生成历史某天的日报
  [ ] 把 daily_log.csv 里某行分钟数改成 abc，程序跳过并提示，其他记录正常

【运行】
  cd /d D:/代码/practice/04_daily_report
  python main.py
  python main.py --date 2026-11-19

【怎么做到「每天自动」】
  正确的做法不是让 Python 常驻内存跑 while True，
  而是：本脚本只负责「跑一次」，定时交给操作系统。
  Windows 上：任务计划程序 → 创建基本任务 → 每天 9:00 →
  程序填 D:\\Python\\python.exe，参数填 main.py，起始位置填本目录。
  这样电脑重启也不影响，脚本崩了也不影响下一次。
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
LOG_CSV = HERE / "data" / "daily_log.csv"
REPORT_DIR = HERE / "reports"
HISTORY_CSV = REPORT_DIR / "history.csv"


def load_day(target: str) -> tuple[list[tuple[int, str]], list[str]]:
    """读取指定日期的所有记录。

    Args:
        target: 日期字符串 YYYY-MM-DD。

    Returns:
        ([(分钟, 内容)], 问题行说明)。
    """
    records: list[tuple[int, str]] = []
    problems: list[str] = []

    with LOG_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        for lineno, row in enumerate(csv.DictReader(f), start=2):
            if (row.get("日期") or "").strip() != target:
                continue
            raw_minutes = (row.get("学习分钟") or "").strip()
            content = (row.get("内容") or "").strip() or "(未填写内容)"
            try:
                records.append((int(raw_minutes), content))
            except ValueError:
                problems.append(f"第 {lineno} 行学习分钟 {raw_minutes!r} 不是整数，已跳过")

    return records, problems


def render(target: str, records: list[tuple[int, str]]) -> str:
    """生成日报正文。

    Args:
        target: 日期。
        records: [(分钟, 内容)]。

    Returns:
        日报文本（Markdown 格式）。
    """
    total = sum(m for m, _ in records)
    hours, minutes = divmod(total, 60)

    lines = [
        f"# {target} 学习日报",
        "",
        f"学习时长：{total} 分钟（{hours} 小时 {minutes} 分）",
        f"记录条数：{len(records)}",
        "",
        "今日内容：",
    ]
    for i, (m, content) in enumerate(records, start=1):
        lines.append(f"  {i}. [{m} 分钟] {content}")

    # 简单的一句话评价，让报告有「读起来是给人看的」感觉
    if total >= 120:
        lines += ["", "评价：今天投入很足，保持这个节奏。"]
    elif total >= 60:
        lines += ["", "评价：达标。明天可以再多 30 分钟。"]
    else:
        lines += ["", "评价：时间偏少，但开始了就比昨天强。"]

    return "\n".join(lines) + "\n"


def upsert_history(target: str, total_minutes: int) -> None:
    """把当天汇总写入 history.csv，同日期覆盖而不是追加。

    Args:
        target: 日期。
        total_minutes: 当天总分钟数。

    Returns:
        None
    """
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 读旧数据 → 用 dict 覆盖同 key → 整体重写。
    # 这是「幂等写入」最通用的模式，比 if 判断有没有存过要可靠。
    rows: dict[str, str] = {}
    if HISTORY_CSV.exists():
        with HISTORY_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("日期"):
                    rows[row["日期"]] = row.get("学习分钟", "0")
    rows[target] = str(total_minutes)

    with HISTORY_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["日期", "学习分钟"])
        writer.writeheader()
        for day in sorted(rows):
            writer.writerow({"日期": day, "学习分钟": rows[day]})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成每日学习报告")
    parser.add_argument("--date", default=date.today().isoformat(), help="日期，默认今天")
    args = parser.parse_args(argv)

    if not LOG_CSV.exists():
        print(f"找不到 {LOG_CSV}")
        return 1

    try:
        records, problems = load_day(args.date)
    except OSError as exc:
        print(f"读取 {LOG_CSV.name} 失败：{exc}")
        return 1

    for msg in problems:
        print(f"[跳过] {msg}")

    if not records:
        print(f"{args.date} 没有学习记录，未生成报告")
        return 1

    text = render(args.date, records)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"{args.date}.txt"
    report_path.write_text(text, encoding="utf-8")

    upsert_history(args.date, sum(m for m, _ in records))

    print(text)
    print(f"已写入 {report_path}")
    print(f"已更新 {HISTORY_CSV.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
