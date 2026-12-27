from pydantic import BaseModel, ConfigDict

class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str | None
    rating: float
    is_open: bool
    price_band: int | None

    model_config = ConfigDict(from_attributes = True)


class RestaurantListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    restaurants: list[RestaurantResponse]
