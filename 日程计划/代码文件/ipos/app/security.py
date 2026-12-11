"""密码哈希与会话令牌：只用标准库 hashlib / secrets，不额外装第三方包。

密码存储格式：pbkdf2_sha256$迭代次数$盐$哈希值
每次哈希都用新的随机盐，所以同一个密码两次入库的结果不同。
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 240_000          # 迭代次数越高越难暴力破解，登录也越慢；24 万次约 50~100ms
SALT_BYTES = 16

SESSION_COOKIE = "ipos_session"
SESSION_HOURS = 12            # 一个班次的有效期，过期需要重新登录


def hash_password(password: str) -> str:
    """把明文密码变成可以安全入库的字符串。"""
    salt = secrets.token_hex(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), ITERATIONS
    ).hex()
    return f"{ALGORITHM}${ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    """校验密码。格式不对、密码不对一律返回 False，不抛异常。

    用 hmac.compare_digest 而不是 ==，比较耗时恒定，避免被计时侧信道猜出密码。
    """
    try:
        algorithm, iterations, salt, expected = stored.split("$")
        iterations = int(iterations)
    except (AttributeError, ValueError):
        return False
    if algorithm != ALGORITHM or iterations <= 0:
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), iterations
    ).hex()
    return hmac.compare_digest(digest, expected)


def new_session_token() -> str:
    """32 字节随机串，猜不到也撞不上，作为数据库会话表的主键。"""
    return secrets.token_urlsafe(32)


def session_expiry(hours: int = SESSION_HOURS) -> str:
    """返回和数据库一致的 'YYYY-MM-DD HH:MM:SS' 字符串，方便直接比大小。"""
    return (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
