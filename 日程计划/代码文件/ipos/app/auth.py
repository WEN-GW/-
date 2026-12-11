"""登录 / 登出：表单提交 + 服务端会话 + HttpOnly Cookie。

会话流程：
1. POST /login 校验账号密码，成功后在 sessions 表插一行随机 token；
2. 把 token 写进 HttpOnly Cookie（JS 读不到，防 XSS 偷走）；
3. 之后每个请求由 main.py 的中间件拿 Cookie 查库，认出是谁；
4. POST /logout 删表里那一行并清 Cookie —— 服务端删了，旧 Cookie 立刻失效。
"""

import json
import logging

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from . import config, repository, security

logger = logging.getLogger("ipos")
router = APIRouter()
templates = Jinja2Templates(directory=str(config.BASE_DIR / "app" / "templates"))


def _safe_next(target: str | None) -> str:
    """只接受站内路径，避免 ?next=https://evil.com 把用户带去外站（开放重定向）。"""
    if not target or not target.startswith("/") or target.startswith("//"):
        return "/"
    if target == "/logout":       # 登录后不该跳去「登出」这种只能 POST 的地址
        return "/"
    return target


@router.get("/login")
def login_page(request: Request, next: str = ""):
    if getattr(request.state, "user", None):
        return RedirectResponse(_safe_next(next), status_code=303)
    return templates.TemplateResponse(
        request, "login.html",
        {"shop_name": config.SHOP_NAME_ZH, "next": _safe_next(next), "error": "", "username": ""},
    )


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(..., max_length=50),
    password: str = Form(..., max_length=128),
    next: str = Form("/"),
):
    username = username.strip()
    user = repository.get_user_by_username(username)

    # 账号不存在和密码错误给同一句提示，别告诉对方哪个账号存在
    if user is None or not security.verify_password(password, user["password_hash"]):
        logger.info(json.dumps(
            {"event": "login_failed", "username": username, "ip": request.client.host if request.client else "-"},
            ensure_ascii=False,
        ))
        return templates.TemplateResponse(
            request, "login.html",
            {"shop_name": config.SHOP_NAME_ZH, "next": _safe_next(next),
             "error": "帳號或密碼不正確", "username": username},
            status_code=401,
        )

    token = security.new_session_token()
    repository.create_session(token=token, user_id=user["id"], expires_at=security.session_expiry())

    logger.info(json.dumps(
        {"event": "login_ok", "username": user["username"], "role": user["role"]},
        ensure_ascii=False,
    ))

    response = RedirectResponse(_safe_next(next), status_code=303)
    response.set_cookie(
        security.SESSION_COOKIE,
        token,
        max_age=security.SESSION_HOURS * 3600,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return response


@router.post("/logout")
def logout(request: Request):
    token = request.cookies.get(security.SESSION_COOKIE)
    if token:
        repository.delete_session(token)
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(security.SESSION_COOKIE, path="/")
    return response
