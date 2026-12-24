# 公司简介模块路由

from fastapi import APIRouter


router = APIRouter(prefix="/company", tags=["公司简介"])


@router.get("/about")
def get_company_about():

    return {"message": "这里是派森科技的公司简介页面"}





