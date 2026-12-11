"""数据库层：建表与初始菜单。金额一律用「分」存整数。"""

import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name_zh     TEXT    NOT NULL,
    name_en     TEXT    NOT NULL DEFAULT '',
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    name_zh      TEXT    NOT NULL,
    name_en      TEXT    NOT NULL DEFAULT '',
    price_cents  INTEGER NOT NULL CHECK (price_cents >= 0),
    is_available INTEGER NOT NULL DEFAULT 1,
    sort_order   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS orders (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    order_no             TEXT    NOT NULL UNIQUE,
    token_no             TEXT    NOT NULL,
    channel              TEXT    NOT NULL CHECK (channel IN ('dine_in','takeaway')),
    status               TEXT    NOT NULL DEFAULT 'pending'
                                 CHECK (status IN ('pending','cooking','ready','done','cancelled')),
    payment_method       TEXT    NOT NULL
                                 CHECK (payment_method IN ('cash','octopus','credit_card')),
    note                 TEXT    NOT NULL DEFAULT '',
    subtotal_cents       INTEGER NOT NULL,
    service_charge_cents INTEGER NOT NULL DEFAULT 0,
    total_cents          INTEGER NOT NULL,
    created_at           TEXT    NOT NULL,
    updated_at           TEXT    NOT NULL
);

-- name_snapshot / unit_price_cents 是下单时的快照，菜单改价后历史订单不受影响
CREATE TABLE IF NOT EXISTS order_items (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id         INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    item_id          INTEGER NOT NULL REFERENCES items(id),
    name_snapshot    TEXT    NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    qty              INTEGER NOT NULL CHECK (qty > 0),
    line_total_cents INTEGER NOT NULL
);

-- 每日取餐号计数器
CREATE TABLE IF NOT EXISTS counters (
    day  TEXT PRIMARY KEY,
    seq  INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_status  ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
CREATE INDEX IF NOT EXISTS idx_items_category ON items(category_id);
"""

SEED_CATEGORIES = [
    ("主食", "Main"),
    ("小食", "Snacks"),
    ("飲品", "Drinks"),
    ("甜品", "Dessert"),
]

# (分类名, 中文名, 英文名, 价格（分）, 排序)
SEED_ITEMS = [
    ("主食", "乾炒牛河", "Beef Chow Fun", 8800, 1),
    ("主食", "揚州炒飯", "Yangzhou Fried Rice", 7800, 2),
    ("主食", "星洲炒米", "Singapore Noodles", 8200, 3),
    ("主食", "沙嗲牛肉麵", "Satay Beef Noodles", 6200, 4),
    ("主食", "餐蛋出前一丁", "Luncheon Meat & Egg Noodles", 4800, 5),
    ("小食", "菠蘿油", "Pineapple Bun with Butter", 2800, 1),
    ("小食", "西多士", "French Toast", 3200, 2),
    ("小食", "炸雞髀", "Fried Chicken Leg", 3800, 3),
    ("小食", "咖喱魚蛋", "Curry Fish Balls", 2500, 4),
    ("飲品", "凍檸茶", "Iced Lemon Tea", 2600, 1),
    ("飲品", "熱奶茶", "Hot Milk Tea", 2200, 2),
    ("飲品", "鴛鴦", "Yuenyeung", 2400, 3),
    ("飲品", "凍咖啡", "Iced Coffee", 2600, 4),
    ("飲品", "檸檬水", "Lemonade", 2000, 5),
    ("甜品", "楊枝甘露", "Mango Pomelo Sago", 4200, 1),
    ("甜品", "紅豆冰", "Red Bean Ice", 3200, 2),
]


@contextmanager
def get_conn():
    """给出一个连接，正常结束自动提交，出错自动回滚。"""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """建表并在首次运行时写入初始菜单，可重复执行。"""
    with get_conn() as conn:
        conn.executescript(SCHEMA)

        row = conn.execute("SELECT COUNT(*) AS n FROM categories").fetchone()
        if row["n"] == 0:
            for idx, (zh, en) in enumerate(SEED_CATEGORIES, start=1):
                conn.execute(
                    "INSERT INTO categories (name_zh, name_en, sort_order) VALUES (?, ?, ?)",
                    (zh, en, idx),
                )

            cat_ids = {
                r["name_zh"]: r["id"]
                for r in conn.execute("SELECT id, name_zh FROM categories").fetchall()
            }

            for cat, zh, en, price, order in SEED_ITEMS:
                conn.execute(
                    """INSERT INTO items
                       (category_id, name_zh, name_en, price_cents, sort_order)
                       VALUES (?, ?, ?, ?, ?)""",
                    (cat_ids[cat], zh, en, price, order),
                )
