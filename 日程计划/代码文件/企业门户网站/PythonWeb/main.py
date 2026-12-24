from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from routers import company

#初始化应用并禁用默认在线文档 URL


app =FastAPI(
    title="派森科技",
    description="Python Web 开发从入门到实践",
    version="1.0.0",
    docs_url=None,
    redoc_url=None
)

#挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")

#配置离线 API 文档路由
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " -API Docs",
        swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui/swagger-ui.css",
    )

#注册业务模块路由
app.include_router(company.router)


# 指定模板文件存放目录
template = Jinja2Templates(directory="templates")

#根路由临时测试
@app.get("/")
async def read_root(request: Request):
    
    return template.TemplateResponse(request, "home.html")