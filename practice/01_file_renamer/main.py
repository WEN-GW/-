"""L1-1 文件批量改名器：把一批文件统一改成「日期_序号_原名」。

【需求】
  1. 遍历指定文件夹，只处理指定扩展名的文件（默认 .txt）
  2. 改名规则：2026-11-20_01_原名.txt
  3. 必须有 --dry-run 干跑模式：只打印「旧名 -> 新名」，一个文件都不动
  4. 幂等：已经改过名的文件再跑一次，绝不能变成 2026-11-20_01_2026-11-20_01_原名
  5. 目标文件名已存在时跳过并提示，不要覆盖

【验收】
  [ ] python main.py --dry-run 能打印全部计划，用 dir 确认文件没动
  [ ] python main.py 执行后文件名正确、文件内容没坏
  [ ] 再执行一次，输出全是「跳过」，文件名不变
  [ ] 改一个扩展名参数，只影响目标类型的文件

【运行】
  cd /d D:/代码/practice/01_file_renamer
  python main.py --dry-run
  python main.py

【这一关真正在练什么】
  干跑（dry-run）+ 幂等（跑两次不会叠加效果）。
  凡是「批量修改真实文件」的操作，先给用户看计划，再动手。
  这个习惯会保护你以后所有的数据。
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

# 已改过名的文件名特征：YYYY-MM-DD_NN_ 开头。
# 用正则来判断「是不是我的产物」，而不是简单地看名字里有没有日期——
# 因为原名本身可能就带日期。这是实现幂等的关键。
RENAMED_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{2,3}_")

DEFAULT_DIR = Path(__file__).with_name("sample")


def build_plan(
    folder: Path,
    ext: str,
    prefix_date: str,
) -> tuple[list[tuple[Path, Path]], list[str]]:
    """生成改名计划，不执行任何修改。

    Args:
        folder: 待处理目录。
        ext: 目标扩展名，带点，如 ".txt"。
        prefix_date: 日期前缀，格式 YYYY-MM-DD。

    Returns:
        (计划列表 [(旧路径, 新路径)], 跳过原因列表)。
    """
    plan: list[tuple[Path, Path]] = []
    skipped: list[str] = []

    # sorted 保证每次运行顺序一致 → 序号稳定 → 幂等可复现
    candidates = sorted(
        p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ext.lower()
    )

    seq = 0
    for path in candidates:
        if RENAMED_PREFIX.match(path.name):
            skipped.append(f"{path.name}（已带日期前缀，跳过）")
            continue

        seq += 1
        new_name = f"{prefix_date}_{seq:02d}_{path.name}"
        target = path.with_name(new_name)

        if target.exists():
            skipped.append(f"{path.name}（目标 {new_name} 已存在，跳过）")
            continue

        plan.append((path, target))

    return plan, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="批量给文件加日期序号前缀")
    parser.add_argument("--dir", default=str(DEFAULT_DIR), help="要处理的目录")
    parser.add_argument("--ext", default=".txt", help="只处理这个扩展名，默认 .txt")
    parser.add_argument("--date", default=date.today().isoformat(), help="日期前缀，默认今天")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只打印计划，不真的改名（强烈建议先跑这个）",
    )
    args = parser.parse_args(argv)

    folder = Path(args.dir)
    if not folder.is_dir():
        print(f"目录不存在：{folder}")
        return 1

    plan, skipped = build_plan(folder, args.ext, args.date)

    for reason in skipped:
        print(f"[跳过] {reason}")

    if not plan:
        print("没有需要改名的文件")
        return 0

    for old, new in plan:
        print(f"{old.name}  ->  {new.name}")

    if args.dry_run:
        print(f"\n[干跑] 共 {len(plan)} 个文件待改名，实际没有修改任何文件。")
        print("确认上面列表没问题后，去掉 --dry-run 再跑一次。")
        return 0

    # 真正执行。逐个 rename，单个失败不影响其它文件。
    ok = 0
    for old, new in plan:
        try:
            old.rename(new)
            ok += 1
        except OSError as exc:
            print(f"[失败] {old.name}：{exc}")

    print(f"\n完成：成功 {ok} 个，跳过 {len(skipped)} 个。")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
