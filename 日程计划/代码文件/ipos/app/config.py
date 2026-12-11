"""集中配置:店名、服务费、端口、数据库位置都在这里。"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("IPOS_DATA_DIR", BASE_DIR / "data"))
DB_PATH = DATA_DIR / "ipos.db"

# 服务费
SERVICE_CHARGE_PCT = int(os.getenv("IPOS_SERVICE_CHARGE_PCT", "10"))

SHOP_NAME_ZH  = os.getenv("IPOS_SHOP_NAME", "香江茶餐廳")
SHOP_NAME_EN = os.getenv("IPOS_SHOP_NAME_EN", "Hong Kong Cha Chaan Teng")
SHOP_ADDRESS = os.getenv("IPOS_SHOP_ADDRESS", "香港九龍旺角西洋菜南街 88 號地下")
SHOP_PHONE = os.getenv("IPOS_SHOP_PHONE", "+852 2345 6789")

HOST = os.getenv("IPOS_HOST", "127.0.0.1")
PORT = int(os.getenv("IPOS_PORT", "8000"))



CURRENCY = "HK$"