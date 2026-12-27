from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length = 8, max_length = 128)
    full_name: str = Field(min_length = 2, max_length = 150)
    address: str = Field(min_length = 5, max_length = 500)
    city: str = Field(min_length = 2, max_length = 100)

    diet: DietType
    allergens: list[str] = Field(default_factory = list)
    default_budget: Decimal = Field(
        default = Decimal("500"),
        gt = 0,
        le = 100000
    )


class UserProfileResponse(BaseModel):
    full_name: str | None
    address: str | None
    city: str
    diet: DietType
    allergens: list[str]
    default_budget: Decimal

    model_config = ConfigDict(from_attributes=True)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
    profile: UserProfileResponse

    model_config = ConfigDict(from_attributes=True)
