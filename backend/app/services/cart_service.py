from decimal import Decimal

from sqlalchemy.orm import Session, joinedload

from app.models import Cart, CartItem, Dish, UserProfile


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


def validate_dish_for_user(
    db: Session,
    user_id: int,
    dish: Dish,
    session_allergens: list[str] | None = None,
):
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )

    if not profile:
        raise ValueError("User profile not found")

    diet = normalize_value(profile.diet)
    veg_type = normalize_value(dish.veg_type)

    allowed_diets = {
        "veg": ["veg"],
        "jain": ["veg"],
        "eggetarian": ["veg", "egg"],
        "nonveg": ["veg", "egg", "nonveg"],
    }

    if diet not in allowed_diets:
        raise ValueError("Invalid diet preference in user profile")

    if veg_type not in allowed_diets[diet]:
        raise ValueError(
            "This dish does not match your dietary preference"
        )

    if diet == "jain" and not dish.jain_friendly:
        raise ValueError("This dish is not Jain-friendly")

    profile_allergens = {
        normalize_allergen(value)
        for value in (profile.allergens or [])
        if isinstance(value, str) and value.strip()
    }

    temporary_allergens = {
        normalize_allergen(value)
        for value in (session_allergens or [])
        if isinstance(value, str) and value.strip()
    }

    blocked_allergens = profile_allergens.union(
        temporary_allergens
    )

    dish_allergens = {
        normalize_allergen(value)
        for value in (dish.allergens or [])
        if isinstance(value, str) and value.strip()
    }

    if blocked_allergens.intersection(dish_allergens):
        raise ValueError(
            "This dish contains an allergen listed in your "
            "profile or current conversation"
        )


def validate_quantity(quantity: int):
    if quantity < 1 or quantity > 50:
        raise ValueError("Quantity must be between 1 and 50")


def get_or_create_cart(db: Session, user_id: int):
    cart = (
        db.query(Cart)
        .filter(Cart.user_id == user_id)
        .first()
    )

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.flush()

    return cart


def add_item_to_cart(
    db: Session,
    user_id: int,
    dish_id: str,
    quantity: int,
    session_allergens: list[str] | None = None,
):
    try:
        validate_quantity(quantity)

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            raise ValueError("Dish not found")

        validate_dish_for_user(
            db,
            user_id,
            dish,
            session_allergens,
        )

        cart = get_or_create_cart(db, user_id)

        cart_item = (
            db.query(CartItem)
            .filter(
                CartItem.cart_id == cart.id,
                CartItem.dish_id == dish_id,
            )
            .first()
        )

        if cart_item:
            new_quantity = cart_item.quantity + quantity
            validate_quantity(new_quantity)
            cart_item.quantity = new_quantity
        else:
            cart_item = CartItem(
                cart_id=cart.id,
                dish_id=dish_id,
                quantity=quantity,
            )
            db.add(cart_item)

        db.commit()

        return get_cart(db, user_id)

    except Exception:
        db.rollback()
        raise


def get_cart(db: Session, user_id: int):
    cart = (
        db.query(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish)
        )
        .filter(Cart.user_id == user_id)
        .first()
    )

    if not cart:
        return {
            "cart_id": None,
            "user_id": user_id,
            "items": [],
            "total_items": 0,
            "total_price": 0.0,
        }

    items = []
    total_price = Decimal("0.00")
    total_items = 0

    for item in cart.items:
        unit_price = Decimal(str(item.dish.price))
        subtotal = unit_price * item.quantity

        total_price += subtotal
        total_items += item.quantity

        items.append({
            "id": item.id,
            "dish_id": item.dish_id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": float(unit_price),
            "subtotal": float(subtotal),
        })

    return {
        "cart_id": cart.id,
        "user_id": user_id,
        "items": items,
        "total_items": total_items,
        "total_price": float(total_price),
    }


def update_cart_item(
    db: Session,
    user_id: int,
    item_id: int,
    quantity: int,
):
    try:
        validate_quantity(quantity)

        cart = (
            db.query(Cart)
            .filter(Cart.user_id == user_id)
            .first()
        )

        if not cart:
            raise ValueError("Cart not found")

        item = (
            db.query(CartItem)
            .filter(
                CartItem.id == item_id,
                CartItem.cart_id == cart.id,
            )
            .first()
        )

        if not item:
            raise ValueError("Cart item not found")

        validate_dish_for_user(
            db,
            user_id,
            item.dish,
        )

        item.quantity = quantity
        db.commit()

        return get_cart(db, user_id)

    except Exception:
        db.rollback()
        raise


def remove_cart_item(
    db: Session,
    user_id: int,
    item_id: int,
):
    cart = (
        db.query(Cart)
        .filter(Cart.user_id == user_id)
        .first()
    )

    if not cart:
        raise ValueError("Cart not found")

    item = (
        db.query(CartItem)
        .filter(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
        .first()
    )

    if not item:
        raise ValueError("Cart item not found")

    db.delete(item)
    db.commit()

    return get_cart(db, user_id)


def clear_cart(db: Session, user_id: int):
    cart = (
        db.query(Cart)
        .filter(Cart.user_id == user_id)
        .first()
    )

    if cart:
        cart.items.clear()
        db.commit()

    return get_cart(db, user_id)