"""账号管理小工具（改密码 / 加员工 / 看账号列表）。

用法（在项目根目录执行，用 .venv 里的 python）：
    .venv\\Scripts\\python.exe tools\\manage.py list
    .venv\\Scripts\\python.exe tools\\manage.py passwd admin 新的密码
    .venv\\Scripts\\python.exe tools\\manage.py adduser 小王 123456 --role kitchen --name 廚房阿姐

改密码会顺带把该账号所有已登录设备踢下线。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import repository  # noqa: E402


def cmd_list(_args) -> int:
    rows = repository.list_users()
    if not rows:
        print("还没有任何账号")
        return 0
    print(f"{'ID':<4}{'帳號':<14}{'名稱':<12}{'角色':<10}{'狀態':<6}建立時間")
    for r in rows:
        state = "啟用" if r["is_active"] else "停用"
        print(f"{r['id']:<4}{r['username']:<14}{r['display_name']:<12}{r['role']:<10}{state:<6}{r['created_at']}")
    return 0


def cmd_passwd(args) -> int:
    if len(args.password) < 6:
        print("密码至少 6 位")
        return 1
    if not repository.set_password(args.username, args.password):
        print(f"账号不存在：{args.username}")
        return 1
    print(f"已修改 {args.username} 的密码，并踢掉该账号所有已登录会话")
    return 0


def cmd_adduser(args) -> int:
    if len(args.password) < 6:
        print("密码至少 6 位")
        return 1
    try:
        user = repository.create_user(
            username=args.username,
            password=args.password,
            display_name=args.name or "",
            role=args.role,
        )
    except Exception as exc:  # 用户名重复时 sqlite 会抛 IntegrityError
        print(f"创建失败：{exc}")
        return 1
    print(f"已创建账号：{user['username']}（{user['role']}）")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="iPOS 账号管理")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列出所有账号").set_defaults(func=cmd_list)

    p = sub.add_parser("passwd", help="修改密码")
    p.add_argument("username")
    p.add_argument("password")
    p.set_defaults(func=cmd_passwd)

    p = sub.add_parser("adduser", help="新增员工账号")
    p.add_argument("username")
    p.add_argument("password")
    p.add_argument("--role", choices=["admin", "cashier", "kitchen"], default="cashier")
    p.add_argument("--name", default="", help="显示名称，例如：收銀阿明")
    p.set_defaults(func=cmd_adduser)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
