import hashlib
import json
import secrets
import hmac

from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session, joinedload

from app.models import (
    Cart,
    CartItem,
    Restaurant,
    CheckoutSession,
    OrderConfirmation,
    Order,
    OrderItem,
)


CONFIRMATION_EXPIRY_MINUTES = 10

DELIVERY_FEE_PER_RESTAURANT = Decimal("0.00")
TAX_RATE = Decimal("0.00")


def normalize_value(value: str) -> str:
    return (
        value.strip()
        .lower()
        .replace(" ", "")
        .replace("-", "")
        .replace("_", "")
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


def get_effective_allergens(
    profile,
    session_allergens: list[str] | None = None,
) -> set[str]:
    profile_allergens = {
        normalize_allergen(item)
        for item in (profile.allergens or [])
        if item and item.strip()
    }

    temporary_allergens = {
        normalize_allergen(item)
        for item in (session_allergens or [])
        if item and item.strip()
    }

    return profile_allergens.union(temporary_allergens)


def is_allowed_by_diet(dish, diet: str) -> bool:
    diet = normalize_value(diet or "")
    veg_type = normalize_value(dish.veg_type or "")

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return veg_type == "veg" and dish.jain_friendly is True

    if diet == "eggetarian":
        return veg_type in {"veg", "egg"}

    if diet == "nonveg":
        return veg_type in {"veg", "egg", "nonveg"}

    return False


def validate_dish_for_user(
    dish,
    profile,
    session_allergens: list[str] | None = None,
) -> None:

    if not is_allowed_by_diet(dish, profile.diet):
        raise ValueError(
            f"{dish.name} does not match your {profile.diet} diet."
        )

    effective_allergens = get_effective_allergens(
        profile,
        session_allergens,
    )

    dish_allergens = {
        normalize_allergen(item)
        for item in (dish.allergens or [])
        if item and item.strip()
    }

    matched_allergens = effective_allergens.intersection(
        dish_allergens
    )

    if matched_allergens:
        raise ValueError(
            f"{dish.name} contains an allergen restricted in your profile or current conversation."
        )


def calculate_totals(
    subtotal: Decimal,
    restaurant_count: int,
) -> dict:

    delivery_fee = (
        DELIVERY_FEE_PER_RESTAURANT * restaurant_count
    )

    tax_amount = (
        subtotal * TAX_RATE
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    total_amount = subtotal + delivery_fee + tax_amount

    return {
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "tax_amount": tax_amount,
        "total_amount": total_amount,
    }


def generate_cart_fingerprint(
    grouped_items: dict,
    user_id: int,
    profile,
    session_allergens: list[str] | None = None,
) -> str:

    effective_allergens = get_effective_allergens(
        profile,
        session_allergens,
    )

    fingerprint_data = {
        "user_id": user_id,
        "diet": normalize_value(profile.diet),
        "allergens": sorted(effective_allergens),
        "restaurants": [],
    }

    for restaurant_id, data in sorted(grouped_items.items()):
        restaurant_items = []

        for item in sorted(
            data["items"],
            key=lambda x: x["dish_id"],
        ):
            restaurant_items.append({
                "dish_id": item["dish_id"],
                "quantity": item["quantity"],
                "unit_price": str(item["unit_price"]),
            })

        fingerprint_data["restaurants"].append({
            "restaurant_id": restaurant_id,
            "items": restaurant_items,
        })

    serialized = json.dumps(
        fingerprint_data,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def preview_checkout(
    db: Session,
    user,
    session_allergens: list[str] | None = None,
) -> dict:

    try:
        profile = user.profile

        if profile is None:
            raise ValueError("User profile was not found.")

        cart = (
            db.query(Cart)
            .options(
                joinedload(Cart.items).joinedload(CartItem.dish)
            )
            .filter(Cart.user_id == user.id)
            .first()
        )

        if cart is None or not cart.items:
            raise ValueError("Your cart is empty.")

        grouped_items = {}
        restaurant_ids = set()

        for cart_item in cart.items:
            dish = cart_item.dish

            if dish is None:
                raise ValueError(
                    "A dish in your cart no longer exists."
                )

            validate_dish_for_user(
                dish,
                profile,
                session_allergens,
            )

            restaurant_ids.add(dish.restaurant_id)

            if dish.restaurant_id not in grouped_items:
                grouped_items[dish.restaurant_id] = {
                    "items": [],
                    "subtotal": Decimal("0.00"),
                }

            unit_price = Decimal(
                str(dish.price)
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            quantity = cart_item.quantity
            item_subtotal = unit_price * quantity

            grouped_items[dish.restaurant_id]["items"].append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": quantity,
                "unit_price": unit_price,
                "subtotal": item_subtotal,
            })

            grouped_items[dish.restaurant_id]["subtotal"] += (
                item_subtotal
            )

        restaurants = (
            db.query(Restaurant)
            .filter(Restaurant.id.in_(restaurant_ids))
            .all()
        )

        restaurant_map = {
            restaurant.id: restaurant
            for restaurant in restaurants
        }

        if len(restaurant_map) != len(restaurant_ids):
            raise ValueError(
                "One or more restaurants no longer exist."
            )

        restaurant_breakdown = []
        subtotal = Decimal("0.00")

        for restaurant_id, data in grouped_items.items():
            restaurant = restaurant_map[restaurant_id]

            if not restaurant.is_open:
                raise ValueError(
                    f"{restaurant.name} is currently closed. "
                    "Remove its items or try again later."
                )

            restaurant_subtotal = data["subtotal"]
            subtotal += restaurant_subtotal

            restaurant_breakdown.append({
                "restaurant_id": restaurant.id,
                "restaurant_name": restaurant.name,
                "items": data["items"],
                "subtotal": restaurant_subtotal,
            })

        totals = calculate_totals(
            subtotal,
            len(restaurant_breakdown),
        )

        fingerprint = generate_cart_fingerprint(
            grouped_items,
            user.id,
            profile,
            session_allergens,
        )

        confirmation_id = secrets.token_urlsafe(32)

        expires_at = (
            datetime.now(timezone.utc)
            + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
        )

        checkout_session = CheckoutSession(
            user_id=user.id,
            status="PREVIEWED",
            subtotal=totals["subtotal"],
            delivery_fee=totals["delivery_fee"],
            tax_amount=totals["tax_amount"],
            total_amount=totals["total_amount"],
        )

        db.add(checkout_session)
        db.flush()

        confirmation = OrderConfirmation(
            confirmation_id=confirmation_id,
            user_id=user.id,
            checkout_session_id=checkout_session.id,
            cart_fingerprint=fingerprint,
            total_amount=totals["total_amount"],
            expires_at=expires_at,
        )

        db.add(confirmation)
        db.commit()

        return {
            "checkout_session_id": checkout_session.id,
            "confirmation_id": confirmation_id,
            "expires_at": expires_at,
            "restaurants": restaurant_breakdown,
            "restaurant_count": len(restaurant_breakdown),
            **totals,
            "requires_confirmation": True,
        }

    except Exception:
        db.rollback()
        raise


def place_checkout(
    db: Session,
    user,
    confirmation_id: str,
    session_allergens: list[str] | None = None,
) -> dict:

    try:
        now = datetime.now(timezone.utc)

        # 1. Lock and retrieve the confirmation.
        confirmation = (
            db.query(OrderConfirmation)
            .filter(
                OrderConfirmation.confirmation_id == confirmation_id
            )
            .with_for_update()
            .first()
        )

        if confirmation is None:
            raise ValueError("Invalid confirmation ID.")

        if confirmation.user_id != user.id:
            raise ValueError(
                "You cannot use another user's confirmation."
            )

        if confirmation.used_at is not None:
            raise ValueError(
                "This confirmation has already been used."
            )

        if confirmation.expires_at <= now:
            raise ValueError(
                "Confirmation expired. Preview your cart again."
            )

        # 2. Lock and retrieve the checkout session.
        checkout_session = (
            db.query(CheckoutSession)
            .filter(
                CheckoutSession.id == confirmation.checkout_session_id
            )
            .with_for_update()
            .first()
        )

        if checkout_session is None:
            raise ValueError("Checkout session not found.")

        if checkout_session.user_id != user.id:
            raise ValueError("Invalid checkout session.")

        if checkout_session.status != "PREVIEWED":
            raise ValueError(
                "This checkout is no longer available."
            )

        # 3. Lock the user's cart.
        cart = (
            db.query(Cart)
            .filter(Cart.user_id == user.id)
            .with_for_update()
            .first()
        )

        if cart is None:
            raise ValueError("Your cart no longer exists.")

        cart_items = (
            db.query(CartItem)
            .options(joinedload(CartItem.dish))
            .filter(CartItem.cart_id == cart.id)
            .all()
        )

        if not cart_items:
            raise ValueError("Your cart is empty.")

        profile = user.profile

        if profile is None:
            raise ValueError("User profile was not found.")

        # 4. Revalidate and group the latest cart items.
        grouped_items = {}
        restaurant_ids = set()

        for cart_item in cart_items:
            dish = cart_item.dish

            if dish is None:
                raise ValueError(
                    "A dish in your cart no longer exists."
                )

            validate_dish_for_user(
                dish,
                profile,
                session_allergens,
            )

            restaurant_id = dish.restaurant_id
            restaurant_ids.add(restaurant_id)

            if restaurant_id not in grouped_items:
                grouped_items[restaurant_id] = {
                    "items": [],
                    "subtotal": Decimal("0.00"),
                }

            unit_price = Decimal(
                str(dish.price)
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            quantity = cart_item.quantity
            item_subtotal = unit_price * quantity

            grouped_items[restaurant_id]["items"].append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": quantity,
                "unit_price": unit_price,
                "subtotal": item_subtotal,
            })

            grouped_items[restaurant_id]["subtotal"] += (
                item_subtotal
            )

        # 5. Check restaurant availability again.
        restaurants = (
            db.query(Restaurant)
            .filter(Restaurant.id.in_(restaurant_ids))
            .all()
        )

        restaurant_map = {
            restaurant.id: restaurant
            for restaurant in restaurants
        }

        if len(restaurant_map) != len(restaurant_ids):
            raise ValueError(
                "One or more restaurants no longer exist."
            )

        for restaurant_id in restaurant_ids:
            restaurant = restaurant_map[restaurant_id]

            if not restaurant.is_open:
                raise ValueError(
                    f"{restaurant.name} is now closed. "
                    "Please preview your cart again."
                )

        # 6. Recalculate totals and verify the original preview.
        subtotal = sum(
            (
                data["subtotal"]
                for data in grouped_items.values()
            ),
            Decimal("0.00"),
        )

        totals = calculate_totals(
            subtotal,
            len(grouped_items),
        )

        current_fingerprint = generate_cart_fingerprint(
            grouped_items,
            user.id,
            profile,
            session_allergens,
        )

        if not hmac.compare_digest(
            current_fingerprint,
            confirmation.cart_fingerprint,
        ):
            raise ValueError(
                "Your cart or allergy restrictions changed after "
                "preview. Please create a new checkout preview."
            )

        if totals["total_amount"] != confirmation.total_amount:
            raise ValueError(
                "Checkout total changed. Please preview your cart again."
            )

        if totals["total_amount"] != checkout_session.total_amount:
            raise ValueError(
                "Checkout session total does not match. "
                "Please create a new preview."
            )

        # 7. Create one order for each restaurant.
        created_orders = []

        for restaurant_id, data in grouped_items.items():
            restaurant = restaurant_map[restaurant_id]

            restaurant_order = Order(
                user_id=user.id,
                checkout_session_id=checkout_session.id,
                restaurant_id=restaurant_id,
                status="PLACED",
                total_amount=data["subtotal"],
            )

            db.add(restaurant_order)
            db.flush()

            for item in data["items"]:
                order_item = OrderItem(
                    order_id=restaurant_order.id,
                    dish_id=item["dish_id"],
                    dish_name=item["dish_name"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                    subtotal=item["subtotal"],
                )

                db.add(order_item)

            created_orders.append({
                "order_id": restaurant_order.id,
                "restaurant_id": restaurant_id,
                "restaurant_name": restaurant.name,
                "status": "PLACED",
                "total_amount": data["subtotal"],
            })

        # 8. Mark the checkout and confirmation as completed.
        confirmation.used_at = now
        checkout_session.status = "PLACED"

        # 9. Clear the cart only after every order is created.
        db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).delete(synchronize_session=False)

        # 10. Commit all changes together.
        db.commit()

        return {
            "checkout_session_id": checkout_session.id,
            "status": "PLACED",
            "orders": created_orders,
            "restaurant_count": len(created_orders),
            "subtotal": totals["subtotal"],
            "delivery_fee": totals["delivery_fee"],
            "tax_amount": totals["tax_amount"],
            "total_amount": totals["total_amount"],
            "message": "Your orders have been placed successfully.",
        }

    except Exception:
        db.rollback()
        raise