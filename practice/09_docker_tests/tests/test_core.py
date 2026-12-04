"""纯函数测试：这里是「先写测试，再写实现」最划算的地方。

写法说明：
  - 一个函数一个 test_xxx，名字就是断言内容的描述
  - 用 parametrize 把「输入 → 期望」摊平成表格，加一个用例只加一行
  - 测试异常用 pytest.raises，不要用 try/except 自己吞
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.core import current_streak, parse_amount, validate_month


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("28.5", Decimal("28.5")),
        ("1,200", Decimal("1200")),
        ("¥9.90", Decimal("9.90")),
        ("0.01", Decimal("0.01")),
        (" 12 ", Decimal("12")),
    ],
)
def test_parse_amount_ok(text: str, expected: Decimal) -> None:
    assert parse_amount(text) == expected


@pytest.mark.parametrize("text", ["abc", "", "  ", "-5", "0", "1.234"])
def test_parse_amount_invalid(text: str) -> None:
    with pytest.raises(ValueError):
        parse_amount(text)


def test_validate_month_ok() -> None:
    assert validate_month("2026-11") == "2026-11"


@pytest.mark.parametrize("text", ["2026-13", "2026-00", "2026/11", "2026-1", "", "abcd-ef"])
def test_validate_month_invalid(text: str) -> None:
    with pytest.raises(ValueError):
        validate_month(text)


def test_streak_today_and_yesterday() -> None:
    today = date(2026, 11, 20)
    days = {today, today - timedelta(days=1), today - timedelta(days=2)}
    assert current_streak(days, today) == 3


def test_streak_today_missing_but_yesterday_done() -> None:
    """规则 2：今天还没打卡，连续不算断。新手最容易漏的分支。"""
    today = date(2026, 11, 20)
    days = {today - timedelta(days=1), today - timedelta(days=2)}
    assert current_streak(days, today) == 2


def test_streak_broken_returns_zero() -> None:
    """规则 3：昨天也没打 → 必须是 0，不是 1。"""
    today = date(2026, 11, 20)
    days = {today - timedelta(days=2), today - timedelta(days=3)}
    assert current_streak(days, today) == 0


def test_streak_empty() -> None:
    assert current_streak(set(), date(2026, 11, 20)) == 0


def test_streak_single_day() -> None:
    today = date(2026, 11, 20)
    assert current_streak({today}, today) == 1
