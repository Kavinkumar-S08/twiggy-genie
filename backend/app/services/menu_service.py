from sqlalchemy.orm import Session

from app.models import Restaurant, Dish


def normalize_value(value: str) -> str:
    return (
        value.strip()
        .lower()
        .replace("-", "")
        .replace("_", "")
        .replace(" ", "")
    )


def normalize_allergen(value: str) -> str:
    value = normalize_value(value)

    aliases = {
        "peanuts": "peanut",
        "groundnuts": "peanut",
        "groundnut": "peanut",
        "treenuts": "treenut",
    }

    return aliases.get(value, value)


def is_allowed_by_diet(veg_type: str, diet: str) -> bool:
    dish_type = normalize_value(veg_type)
    diet = normalize_value(diet)

    if diet in {"veg", "jain"}:
        return dish_type == "veg"

    if diet == "eggetarian":
        return dish_type in {"veg", "egg"}

    if diet == "nonveg":
        return dish_type in {"veg", "egg", "nonveg"}

    return False


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    diet: str | None = None,
    allergens: list[str] | None = None,
    max_price: float | None = None,
    spice_level: int | None = None,
    min_rating: float | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if not restaurant:
        return None

    query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    if max_price is not None:
        query = query.filter(Dish.price <= max_price)

    if spice_level is not None:
        query = query.filter(
            Dish.spice_level == spice_level
        )

    if min_rating is not None:
        query = query.filter(Dish.rating >= min_rating)

    if search:
        query = query.filter(
            Dish.name.ilike(f"%{search}%")
        )

    dishes = query.order_by(
        Dish.rating.desc()
    ).all()

    blocked_allergens = {
        normalize_allergen(item)
        for item in (allergens or [])
        if isinstance(item, str) and item.strip()
    }

    filtered_dishes = []

    for dish in dishes:
        if diet and not is_allowed_by_diet(
            dish.veg_type, diet
        ):
            continue

        dish_allergens = {
            normalize_allergen(item)
            for item in (dish.allergens or [])
            if isinstance(item, str) and item.strip()
        }

        if blocked_allergens.intersection(dish_allergens):
            continue

        if normalize_value(diet or "") == "jain":
            if not dish.jain_friendly:
                continue

        filtered_dishes.append(dish)

    total = len(filtered_dishes)

    paginated_dishes = filtered_dishes[
        offset:offset + limit
    ]

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total": total,
        "limit": limit,
        "offset": offset,
        "dishes": paginated_dishes,
    }