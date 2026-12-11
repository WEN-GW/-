"""业务逻辑层：算钱、校验菜品、控制订单状态流转。"""

from . import config, repository
from .errors import AppError
from .schemas import OrderCreate

ALLOWED_TRANSITIONS = {
    "pending": {"cooking", "cancelled"},
    "cooking": {"ready", "cancelled"},
    "ready": {"done", "cancelled"},
    "done": set(),
    "cancelled": set(),
}


def format_cents(cents: int) -> str:
    """8800 -> '88.00'。"""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def money(cents: int) -> str:
    """8800 -> 'HK$88.00'。"""
    return f"{config.CURRENCY}{format_cents(cents)}"


def calc_service_charge(subtotal_cents: int, channel: str) -> int:
    """堂食收加一，外卖不收；+50 再整除 100 是整数版四舍五入。"""
    if channel != "dine_in":
        return 0
    return (subtotal_cents * config.SERVICE_CHARGE_PCT + 50) // 100


def place_order(payload: OrderCreate) -> dict:
    """下单：合并重复菜品、按库里的价格算钱、写库。"""
    wanted: dict[int, int] = {}
    for line in payload.items:
        wanted[line.item_id] = wanted.get(line.item_id, 0) + line.qty

    db_items = repository.get_items_by_ids(list(wanted.keys()))

    lines: list[dict] = []
    subtotal = 0
    for item_id, qty in wanted.items():
        item = db_items.get(item_id)
        if item is None:
            raise AppError("ITEM_NOT_FOUND", f"菜品 id={item_id} 不存在", 404)
        if not item["is_available"]:
            raise AppError("ITEM_UNAVAILABLE", f"「{item['name_zh']}」已售完", 409)

        unit = item["price_cents"]
        line_total = unit * qty
        subtotal += line_total
        lines.append({
            "item_id": item_id,
            "name_snapshot": item["name_zh"],
            "unit_price_cents": unit,
            "qty": qty,
            "line_total_cents": line_total,
        })

    service = calc_service_charge(subtotal, payload.channel)

    return repository.create_order(
        channel=payload.channel,
        payment_method=payload.payment_method,
        note=payload.note.strip(),
        subtotal_cents=subtotal,
        service_charge_cents=service,
        total_cents=subtotal + service,
        lines=lines,
    )


def change_status(order_id: int, new_status: str) -> dict:
    current = repository.get_status(order_id)
    if current is None:
        raise AppError("ORDER_NOT_FOUND", "订单不存在", 404)
    if new_status == current:
        return repository.get_order(order_id)
    if new_status not in ALLOWED_TRANSITIONS[current]:
        raise AppError(
            "INVALID_TRANSITION",
            f"订单状态不能从 {current} 变为 {new_status}",
            409,
        )
    repository.update_status(order_id, new_status)
    return repository.get_order(order_id)


def get_order_or_404(order_id: int) -> dict:
    order = repository.get_order(order_id)
    if order is None:
        raise AppError("ORDER_NOT_FOUND", "订单不存在", 404)
    return order
