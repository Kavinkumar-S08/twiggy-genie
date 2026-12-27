from decimal import Decimal
from pydantic import BaseModel, Field

from app.schemas.user import DietType


class EvaluationTokenRequest(BaseModel):
    diet: DietType
    allergens: list[str] = Field(default_factory = list)
    city: str = Field(min_length = 2, max_length = 100)
    budget: Decimal = Field(gt = 0, le = 100000)


class EvaluationTokenResponse(BaseModel):
    token: str
