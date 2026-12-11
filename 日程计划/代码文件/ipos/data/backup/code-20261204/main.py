"""应用入口：路由、模板、静态文件、日志与错误处理。

启动: D:\\Python\\python.exe -m uvicorn app.main:app --reload --port 8000
"""

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from . import repository

import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import config, repository, services
from . db import init_db
from .errors import AppError
from .schemas import OrderCreate, StatusUpdate

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("ipos")                    


@asynccontextmanager                                   
async def lifespan(app: FastAPI):
    init_db()
    logger.info(json.dumps({"event": "startup"}, ensure_ascii=False))
    yield                                              
    logger.info(json.dumps({"event": "shutdown"}, ensure_ascii=False))


app = FastAPI(
    title="HK-iPOS 點餐機",
    description="香港茶餐廳點餐系統(FastAPI + SQLite)",
    version="1.0.0",
    lifespan=lifespan,                              
)


app.mount("/static", StaticFiles(directory=str(config.BASE_DIR / "app" / "static")), name="static")

templates = Jinja2Templates(directory=str(config.BASE_DIR / "app" / "templates"))

templates.env.filters["money"] = services.money

@app.exception_handler(AppError)                      
async def _app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(RequestValidationError)        
async def _validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": "请求参数不合法",
                           "details": exc.errors()}},
    )


@app.get("/health")                                    
def health():
    return {"status": "ok"}



@app.get("/")
def page_pos(request: Request):
    return templates.TemplateResponse(request, "pos.html", {
        "shop_name": config.SHOP_NAME_ZH,
        "shop_name_en": config.SHOP_NAME_EN,
        "service_pct": config.SERVICE_CHARGE_PCT,
        "currency": config.CURRENCY,
    })


@app.get("/api/menu")
def api_menu():
    return {"categories": repository.list_menu()}



@app.post("/api/orders", status_code=201)
def api_create_order(payload: OrderCreate):
    return {"order": services.place_order(payload)}



@app.get("/kitchen")
def page_kitchen(request: Request):
    return templates.TemplateResponse(request, "kitchen.html", {
        "shop_name": config.SHOP_NAME_ZH,
    })


@app.get("/api/orders")
def api_list_orders(status: str = "pending,cooking,ready", limit: int = 100):
    wanted = [s.strip() for s in status.split(",") if s.strip()]
    valid = {"pending", "cooking", "ready", "done", "cancelled"}
    if not wanted or any(s not in valid for s in wanted):
        raise AppError("INVALID_STATUS", f"status 必须是 {sorted(valid)} 的组合", 400)
    limit = max(1, min(limit, 300))                    # ①
    return {"orders": repository.list_orders(wanted, limit)}


@app.patch("/api/orders/{order_id}/status")
def api_update_status(order_id: int, payload: StatusUpdate):
    return {"order": services.change_status(order_id, payload.status)}



@app.get("/receipt/{order_id}")
def page_receipt(request: Request, order_id: int):
    order = services.get_order_or_404(order_id)
    return templates.TemplateResponse(request, "receipt.html", {
        "order": order,
        "shop_name": config.SHOP_NAME_ZH,
        "shop_address": config.SHOP_ADDRESS,
        "shop_phone": config.SHOP_PHONE,
    })