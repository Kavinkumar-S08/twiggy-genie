from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.restaurant import RestaurantListResponse
from app.services.restaurant_service import search_restaurants


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"],
)


@router.get("", response_model=RestaurantListResponse)
def get_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    is_open: bool | None = None,
    search: str | None = None,
    vegetarian_friendly: bool = False,
    vegetarian_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    total, restaurants = search_restaurants(
        db = db,
        city = city,
        cuisine = cuisine,
        min_rating = min_rating,
        is_open = is_open,
        search = search,
        vegetarian_friendly = vegetarian_friendly,
        vegetarian_only = vegetarian_only,
        limit = limit,
        offset = offset,
    )

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "restaurants": restaurants,
    }