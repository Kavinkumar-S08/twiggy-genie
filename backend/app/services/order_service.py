from sqlalchemy.orm import Session, joinedload

from app.models import Order, CheckoutSession


def get_user_orders(db: Session, user_id: int, skip: int = 0, limit: int = 20):
    query = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
    )

    total = query.count()

    orders = (
        query
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "orders": orders,
    }


def get_order_by_id(db: Session, user_id: int, order_id: int):
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(
            Order.id == order_id,
            Order.user_id == user_id,
        )
        .first()
    )

    if order is None:
        raise ValueError("Order not found.")

    return order


def get_checkout_tracking(db: Session, user_id: int, checkout_session_id: int):
    checkout = (
        db.query(CheckoutSession)
        .options(
            joinedload(CheckoutSession.orders)
            .joinedload(Order.items)
        )
        .filter(
            CheckoutSession.id == checkout_session_id,
            CheckoutSession.user_id == user_id,
        )
        .first()
    )

    if checkout is None:
        raise ValueError("Checkout session not found.")

    orders = checkout.orders

    return {
        "checkout_session_id": checkout.id,
        "status": checkout.status,
        "subtotal": checkout.subtotal,
        "delivery_fee": checkout.delivery_fee,
        "tax_amount": checkout.tax_amount,
        "total_amount": checkout.total_amount,
        "created_at": checkout.created_at,
        "restaurant_count": len(orders),
        "orders": orders,
    }


def cancel_order(db: Session, user_id: int, order_id: int):
    try:
        order = (
            db.query(Order)
            .filter(
                Order.id == order_id,
                Order.user_id == user_id,
            )
            .with_for_update()
            .first()
        )

        if order is None:
            raise ValueError("Order not found.")

        if order.status == "CANCELLED":
            raise ValueError("This order is already cancelled.")

        if order.status not in {"PLACED", "ACCEPTED"}:
            raise ValueError(
                f"Order cannot be cancelled when status is {order.status}."
            )

        order.status = "CANCELLED"

        db.flush()

        checkout = (
            db.query(CheckoutSession)
            .filter(
                CheckoutSession.id == order.checkout_session_id
            )
            .with_for_update()
            .first()
        )

        if checkout is not None:
            statuses = [
                item.status
                for item in checkout.orders
            ]

            if all(status == "CANCELLED" for status in statuses):
                checkout.status = "CANCELLED"

            elif any(status == "CANCELLED" for status in statuses):
                checkout.status = "PARTIALLY_CANCELLED"

        db.commit()

        return {
            "order_id": order.id,
            "checkout_session_id": order.checkout_session_id,
            "status": order.status,
            "message": "Order cancelled successfully.",
        }

    except Exception:
        db.rollback()
        raise
