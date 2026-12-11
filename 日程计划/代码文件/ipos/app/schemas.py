"""请求与响应的数据模型，FastAPI 用它们做校验并生成 /docs 文档。"""

from typing import Literal

from pydantic import BaseModel, Field

Channel = Literal["dine_in", "takeaway"]
PaymentMethod = Literal["cash", "octopus", "credit_card"]
OrderStatus = Literal["pending", "cooking", "ready", "done", "cancelled"]


class OrderItemIn(BaseModel):
    item_id: int = Field(gt=0, description="菜品 id")
    qty: int = Field(ge=1, le=99, description="数量，1~99 份")


class OrderCreate(BaseModel):
    channel: Channel = Field(description="dine_in=堂食，takeaway=外卖")
    payment_method: PaymentMethod = Field(description="cash=现金，octopus=八达通，credit_card=信用卡")
    note: str = Field(default="", max_length=100, description="备注，例如「少甜」「走冰」")
    items: list[OrderItemIn] = Field(min_length=1, description="订单明细")


class StatusUpdate(BaseModel):
    status: OrderStatus