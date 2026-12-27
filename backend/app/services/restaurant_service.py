from sqlalchemy.orm import Session
from sqlalchemy import exists

from app.models import Restaurant, Dish


def search_restaurants(
    db: Session,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    is_open: bool | None = None,
    search: str | None = None,
    vegetarian_friendly: bool = False,
    vegetarian_only: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(
            Restaurant.city.ilike(city)
        )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    if is_open is not None:
        query = query.filter(
            Restaurant.is_open == is_open
        )

    if search:
        query = query.filter(
            Restaurant.name.ilike(f"%{search}%")
        )

    if vegetarian_friendly:
        query = query.filter(
            exists().where(
                Dish.restaurant_id == Restaurant.id,
                Dish.veg_type == "veg"
            )
        )

    if vegetarian_only:
        query = query.filter(
            ~exists().where(
                Dish.restaurant_id == Restaurant.id,
                Dish.veg_type.in_(["nonveg", "egg"])
            )
        )

        query = query.filter(
            exists().where(
                Dish.restaurant_id == Restaurant.id,
                Dish.veg_type == "veg"
            )
        )
        
    total = query.count()

    restaurants = (
        query
        .order_by(Restaurant.rating.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return total, restaurants
