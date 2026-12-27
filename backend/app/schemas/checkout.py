from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CheckoutItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class RestaurantCheckoutResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: list[CheckoutItemResponse]
    subtotal: Decimal


class CheckoutPreviewResponse(BaseModel):
    checkout_session_id: int
    confirmation_id: str
    expires_at: datetime

    restaurants: list[RestaurantCheckoutResponse]
    restaurant_count: int

    subtotal: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    total_amount: Decimal

    requires_confirmation: bool

    model_config = ConfigDict(from_attributes=True)


class CheckoutPreviewRequest(BaseModel):
    session_allergens: list[str] = Field(default_factory=list)


class CheckoutPlaceRequest(BaseModel):
    confirmation_id: str = Field(
        min_length=20,
        max_length=200,
    )
    session_allergens: list[str] = Field(default_factory=list)
