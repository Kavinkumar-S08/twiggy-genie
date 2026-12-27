from pydantic import BaseModel, Field


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)
    session_allergens: list[str] = Field(default_factory=list)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemResponse(BaseModel):
    id: int
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: float
    subtotal: float


class CartResponse(BaseModel):
    cart_id: int | None = None
    user_id: int
    items: list[CartItemResponse]
    total_items: int
    total_price: float
