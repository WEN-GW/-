"""L0 热身体检：读一个 txt，把每行数字求和，结果写进另一个 txt。

【需求】
  1. 读 numbers.txt，逐行把数字加起来
  2. 结果写进 result.txt（只有一行数字，不带单位、不带空行）
  3. 文件不存在 → 打印「找不到 numbers.txt」，而不是抛一屏红字
  4. 某一行是 abc 之类的脏数据 → 跳过它并提示第几行，程序继续跑

【验收】
  [ ] 把 numbers.txt 改名后运行，输出友好提示且退出码非 0
  [ ] numbers.txt 里塞一行 abc，程序仍能算出正确结果
  [ ] result.txt 只有一行数字

【运行】
  cd /d D:/代码/practice/00_hello_io
  python main.py
  python main.py numbers.txt out.txt

【这一关真正在练什么】
  不是加法，是「文件不存在怎么办」和「脏数据怎么办」——
  这两个问题会出现在你以后写的每一个程序里。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 用 __file__ 定位，而不是相对路径。
# 为什么：相对路径是相对「当前工作目录」，你在别的目录运行脚本就会找不到文件，
# 这是新手最常见的 FileNotFoundError 来源。
DEFAULT_INPUT = Path(__file__).with_name("numbers.txt")
DEFAULT_OUTPUT = Path(__file__).with_name("result.txt")


def read_numbers(path: Path) -> tuple[list[float], list[str]]:
    """逐行读取数字。

    Args:
        path: 输入文件路径。

    Returns:
        (合法数字列表, 问题行说明列表)。调用方负责把问题行打印出来。

    Raises:
        OSError: 文件打不开（权限、被占用等）。调用方统一处理。
    """
    numbers: list[float] = []
    problems: list[str] = []

    with path.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:  # 空行直接跳过，不算问题
                continue
            try:
                numbers.append(float(line))
            except ValueError:
                # 关键：不要用裸 except，也不要在 except 里 pass。
                # 记下问题行，让用户能定位到具体哪一行出了问题。
                problems.append(f"第 {lineno} 行 {line!r} 不是数字，已跳过")

    return numbers, problems


def main(argv: list[str]) -> int:
    """程序入口。

    Args:
        argv: 命令行参数，argv[0] 是脚本名。

    Returns:
        进程退出码，0 表示成功，非 0 表示失败（方便写进批处理/CI 判断）。
    """
    in_path = Path(argv[1]) if len(argv) > 1 else DEFAULT_INPUT
    out_path = Path(argv[2]) if len(argv) > 2 else DEFAULT_OUTPUT

    # 先判存在，再打开。直接 open 也能报错，但报错信息是英文 traceback，
    # 对使用者不友好；主动检查能给出「人话」提示。
    if not in_path.exists():
        print(f"找不到 {in_path}")
        print("请确认文件路径是否正确，当前工作目录是：" + str(Path.cwd()))
        return 1

    try:
        numbers, problems = read_numbers(in_path)
    except OSError as exc:
        print(f"读取 {in_path.name} 失败：{exc}")
        return 1

    for msg in problems:
        print(f"[跳过] {msg}")

    if not numbers:
        print("没有任何合法数字，未生成结果文件")
        return 1

    total = sum(numbers)

    # write_text 会自动创建/覆盖文件；结尾只留一个换行，避免出现多余空行。
    out_path.write_text(f"{total}\n", encoding="utf-8")

    print(f"共 {len(numbers)} 个数字，合计 {total}")
    print(f"已写入 {out_path}")
    return 0


if __name__ == "__main__":
    # 用 raise SystemExit 传退出码，比 sys.exit 更明确，也方便被测试调用
    raise SystemExit(main(sys.argv))
