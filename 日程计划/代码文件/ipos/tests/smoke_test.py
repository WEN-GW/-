"""冒烟测试：服务需先在 8000 端口运行，然后 D:\\Python\\python.exe tests\\smoke_test.py"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.getenv("IPOS_TEST_BASE", "http://127.0.0.1:8000")
ADMIN = ("admin", "admin123")   # 首次启动自动创建的账号，改过密码就改这里
COOKIE = ""                     # 登录后拿到的会话 Cookie，后面的请求都要带上
passed = 0
failed = 0


def call(method: str, path: str, body: dict | None = None):
    """返回 (状态码, JSON)，不抛异常，方便断言错误码。"""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if COOKIE:
        headers["Cookie"] = COOKIE
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"raw": raw}


def check(name: str, cond: bool, detail: str = ""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  OK   {name}")
    else:
        failed += 1
        print(f"  FAIL {name} {detail}")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """不让 urllib 自动跟随 302/303，方便断言登录的跳转行为。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main() -> int:
    global COOKIE

    print("[0] 登录")
    try:
        urllib.request.urlopen(urllib.request.Request(BASE + "/api/menu"), timeout=5)
        check("未登录也能访问（说明登录保护没生效）", False)
    except urllib.error.HTTPError as e:
        check("未登录访问接口返回 401", e.code == 401, f"实际 {e.code}")

    form = urllib.parse.urlencode(
        {"username": ADMIN[0], "password": ADMIN[1], "next": "/"}
    ).encode()
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(urllib.request.Request(
            BASE + "/login", data=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ), timeout=5)
        check("登录成功并跳转", False, "没有收到重定向")
    except urllib.error.HTTPError as e:
        set_cookie = e.headers.get("Set-Cookie", "")
        check("登录成功并跳转(303)", e.code == 303, f"实际 {e.code}")
        check("下发会话 Cookie", "ipos_session=" in set_cookie, set_cookie[:60])
        COOKIE = set_cookie.split(";")[0]

    print("[1] 健康检查")
    st, _ = call("GET", "/health")
    check("/health 返回 200", st == 200)
    st, _ = call("GET", "/ready")
    check("/ready 返回 200", st == 200)

    print("[2] 菜单")
    st, data = call("GET", "/api/menu")
    cats = data.get("categories", [])
    check("菜单返回 200", st == 200)
    check("至少 4 个分类", len(cats) >= 4, f"实际 {len(cats)}")
    first_item = cats[0]["items"][0] if cats and cats[0]["items"] else None
    check("菜品带价格(分)", bool(first_item) and first_item["price_cents"] > 0)

    print("[3] 下单：堂食 2 份主食 + 1 份饮品")
    main_item = cats[0]["items"][0]
    drink = cats[2]["items"][0]
    payload = {
        "channel": "dine_in",
        "payment_method": "octopus",
        "note": "少甜",
        "items": [
            {"item_id": main_item["id"], "qty": 2},
            {"item_id": drink["id"], "qty": 1},
        ],
    }
    st, data = call("POST", "/api/orders", payload)
    order = data.get("order", {})
    check("下单返回 201", st == 201, f"实际 {st} {data}")
    check("有取餐号", bool(order.get("token_no")), str(order.get("token_no")))
    check("有订单号", str(order.get("order_no", "")).startswith("HK"))
    check("状态为 pending", order.get("status") == "pending")
    check("明细 2 行", len(order.get("items", [])) == 2)

    # 小计 = 菜价×2 + 饮品价；加一 10% 四舍五入到分
    expect_sub = main_item["price_cents"] * 2 + drink["price_cents"]
    expect_svc = (expect_sub * 10 + 50) // 100
    check("小计正确", order.get("subtotal_cents") == expect_sub, f"{order.get('subtotal_cents')} vs {expect_sub}")
    check("加一正确", order.get("service_charge_cents") == expect_svc)
    check("总额 = 小计 + 服务费", order.get("total_cents") == expect_sub + expect_svc)

    order_id = order["id"]

    print("[4] 外卖：不收服务费")
    st, data = call("POST", "/api/orders", {
        "channel": "takeaway", "payment_method": "cash", "note": "",
        "items": [{"item_id": drink["id"], "qty": 1}],
    })
    o2 = data.get("order", {})
    check("外卖下单成功", st == 201)
    check("外卖服务费为 0", o2.get("service_charge_cents") == 0)
    check("外卖总额 = 小计", o2.get("total_cents") == o2.get("subtotal_cents"))

    print("[5] 参数校验与业务规则")
    st, data = call("POST", "/api/orders", {
        "channel": "dine_in", "payment_method": "cash", "items": [{"item_id": drink["id"], "qty": 0}],
    })
    check("数量 0 被拒(422)", st == 422, f"实际 {st}")
    check("错误结构规范", "error" in data and data["error"]["code"] == "VALIDATION_ERROR")

    st, data = call("POST", "/api/orders", {
        "channel": "dine_in", "payment_method": "cash", "items": [],
    })
    check("空明细被拒(422)", st == 422, f"实际 {st}")

    st, data = call("POST", "/api/orders", {
        "channel": "dine_in", "payment_method": "cash", "items": [{"item_id": 999999, "qty": 1}],
    })
    check("不存在菜品 404", st == 404, f"实际 {st}")

    st, data = call("GET", "/api/orders?status=active")
    check("非法状态 400", st == 400, f"实际 {st}")

    print("[6] 厨房状态流转")
    st, _ = call("PATCH", f"/api/orders/{order_id}/status", {"status": "cooking"})
    check("pending → cooking", st == 200)
    st, data = call("PATCH", f"/api/orders/{order_id}/status", {"status": "done"})
    check("禁止 cooking → done(409)", st == 409, f"实际 {st}")
    check("返回 INVALID_TRANSITION", data.get("error", {}).get("code") == "INVALID_TRANSITION")
    st, _ = call("PATCH", f"/api/orders/{order_id}/status", {"status": "ready"})
    check("cooking → ready", st == 200)
    st, _ = call("PATCH", f"/api/orders/{order_id}/status", {"status": "done"})
    check("ready → done", st == 200)
    st, _ = call("PATCH", "/api/orders/999999/status", {"status": "cooking"})
    check("不存在订单 404", st == 404)

    print("[7] 菜单拉取与页面")
    st, data = call("GET", "/api/orders?status=pending,cooking,ready")
    check("厨房拉单 200", st == 200)
    check("返回列表", isinstance(data.get("orders"), list))

    for path in ["/", "/kitchen", f"/receipt/{order_id}"]:
        req = urllib.request.Request(BASE + path, headers={"Cookie": COOKIE})
        with urllib.request.urlopen(req, timeout=5) as r:
            html = r.read().decode()
        check(f"页面 {path} 200 且有 HTML", r.status == 200 and "<html" in html.lower())

    print(f"\n通过 {passed} 项，失败 {failed} 项")
    if failed == 0:
        print("全部通过 ✅")
        return 0
    print("有失败项 ❌")
    return 1


if __name__ == "__main__":
    sys.exit(main())
