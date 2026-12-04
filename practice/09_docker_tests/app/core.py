"""纯函数模块：不依赖数据库、不依赖网络，所以可以被测试彻底覆盖。

这一关的核心观点：
  把「算钱的逻辑」和「收发请求的逻辑」分开写。
  前者是纯函数（同样输入永远同样输出），后者才是 FastAPI 的职责。
  混在一起写，你就只能靠「打开浏览器点一遍」来验证，那是不可重复的。
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation


def parse_amount(text: str) -> Decimal:
    """解析金额，必须为正且最多两位小数。

    Args:
        text: 用户输入，允许带逗号和货币符号。

    Returns:
        金额 Decimal。

    Raises:
        ValueError: 非数字、非正数、或小数超过两位。
    """
    cleaned = (text or "").strip().replace(",", "").replace("¥", "").replace("￥", "")
    if not cleaned:
        raise ValueError("金额不能为空")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"金额格式不对：{text!r}") from exc
    if amount <= 0:
        raise ValueError("金额必须大于 0")
    if -amount.as_tuple().exponent > 2:
        raise ValueError("金额最多两位小数")
    return amount


def validate_month(text: str) -> str:
    """校验 YYYY-MM 格式的月份。

    Args:
        text: 月份字符串。

    Returns:
        规范化后的月份。

    Raises:
        ValueError: 格式不合法或月份不在 01-12。
    """
    text = (text or "").strip()
    if len(text) != 7 or text[4] != "-":
        raise ValueError(f"月份格式不对：{text!r}，应为 2026-11")
    year, _, month = text.partition("-")
    if not (year.isdigit() and month.isdigit()):
        raise ValueError(f"月份格式不对：{text!r}，应为 2026-11")
    if not 1 <= int(month) <= 12:
        raise ValueError(f"月份不存在：{text}")
    return text


def current_streak(days: set[date], today: date) -> int:
    """计算连续打卡天数。

    Args:
        days: 已打卡日期集合。
        today: 视为「今天」的日期。

    Returns:
        连续天数。

    Cases:
        今天打了 → 从今天往前数
        今天没打但昨天打了 → 从昨天往前数
        昨天也没打 → 0
    """
    if today in days:
        cursor = today
    elif today - timedelta(days=1) in days:
        cursor = today - timedelta(days=1)
    else:
        return 0

    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak
