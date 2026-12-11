"""登录/权限冒烟测试。服务需先运行，然后：
    .venv\\Scripts\\python.exe tests\\auth_test.py [http://127.0.0.1:8000]
"""

import http.cookiejar
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
USERNAME = "admin"
PASSWORD = "admin123"

passed = 0
failed = 0


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """3xx 不自动跳转，这样才能断言「跳去哪个地址」。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(jar), NoRedirect
)


def call(method: str, path: str, data: dict | None = None):
    """返回 (状态码, 响应头, 正文文本)。3xx 也当正常响应返回。"""
    body = None
    headers = {}
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(BASE + path, data=body, method=method, headers=headers)
    try:
        with opener.open(req, timeout=5) as r:
            return r.status, r.headers, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode()


def check(name: str, cond: bool, detail: str = ""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  OK   {name}")
    else:
        failed += 1
        print(f"  FAIL {name} {detail}")


print(f"目标服务：{BASE}\n")

# 1. 未登录时全部拦住
status, headers, body = call("GET", "/api/menu")
check("未登入访问 /api/menu 返回 401", status == 401, f"实际 {status}")
check("401 是 JSON 错误体", "UNAUTHORIZED" in body, body[:80])

status, headers, _ = call("GET", "/")
check("未登入访问 / 跳登录页", status == 303, f"实际 {status}")
check("跳转带 next 参数", "/login?next=" in headers.get("Location", ""), headers.get("Location", ""))

status, _, body = call("GET", "/login")
check("登录页可访问", status == 200 and "登 入" in body, f"实际 {status}")

# 2. 错误密码不通过
status, _, body = call("POST", "/login", {"username": USERNAME, "password": "wrong-password", "next": "/"})
check("密码错误返回 401 并提示", status == 401 and "帳號或密碼不正確" in body, f"实际 {status}")
check("密码错误不下发会话 Cookie", not any(c.name == "ipos_session" for c in jar), str([c.name for c in jar]))

# 3. 正确密码
status, headers, _ = call("POST", "/login", {"username": USERNAME, "password": PASSWORD, "next": "/kitchen"})
check("登录成功跳回 next", status == 303 and headers.get("Location") == "/kitchen", headers.get("Location", ""))
cookie = next((c for c in jar if c.name == "ipos_session"), None)
check("下发 HttpOnly 会话 Cookie", cookie is not None and cookie.has_nonstandard_attr("HttpOnly"), str(cookie))

# 4. 登录后可访问
status, _, body = call("GET", "/api/menu")
check("登录后 /api/menu 返回 200", status == 200 and "categories" in body, f"实际 {status}")

status, _, body = call("GET", "/")
check("登录后 / 正常渲染", status == 200 and "登出" in body, f"实际 {status}")

status, _, body = call("GET", "/kitchen")
check("登录后厨房屏正常渲染", status == 200 and "待處理" in body, f"实际 {status}")

# 5. 开放重定向防护
call("POST", "/logout")
status, headers, _ = call("POST", "/login", {"username": USERNAME, "password": PASSWORD, "next": "//evil.example.com"})
check("next 指向外站时被丢弃", headers.get("Location") == "/", headers.get("Location", ""))

# 6. 登出
status, headers, _ = call("POST", "/logout")
check("登出后跳登录页", status == 303 and headers.get("Location") == "/login", headers.get("Location", ""))
status, _, _ = call("GET", "/api/menu")
check("登出后接口重新要求登录", status == 401, f"实际 {status}")

print(f"\n通过 {passed} 项，失败 {failed} 项")
sys.exit(1 if failed else 0)
