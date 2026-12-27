from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class OrderItemResponse(BaseModel):
    id: int
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes = True)


class OrderResponse(BaseModel):
    id: int
    checkout_session_id: int
    restaurant_id: str
    status: str
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime | None = None

    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes =True)


class OrderListResponse(BaseModel):
    total: int
    orders: list[OrderResponse]


class CheckoutTrackingResponse(BaseModel):
    checkout_session_id: int
    status: str
    subtotal: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    created_at: datetime

    restaurant_count: int
    orders: list[OrderResponse]

    model_config = ConfigDict(from_attributes = True)
