import logging
import os
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.database.connection import SessionLocal
from app.models import CheckoutSession, Order


logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = int(
    os.getenv("ORDER_SIMULATOR_POLL_SECONDS", "5")
)

STATUS_DURATION_SECONDS = int(
    os.getenv("ORDER_STATUS_DURATION_SECONDS", "20")
)

STATUS_TRANSITIONS = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
}

STATUS_RANK = {
    "PLACED": 1,
    "ACCEPTED": 2,
    "PREPARING": 3,
    "OUT_FOR_DELIVERY": 4,
    "DELIVERED": 5,
}


def update_checkout_status(db, checkout_session_id: int):
    checkout = db.get(CheckoutSession, checkout_session_id)

    if checkout is None:
        return

    order_statuses = db.scalars(
        select(Order.status).where(
            Order.checkout_session_id == checkout_session_id
        )
    ).all()

    if not order_statuses:
        return

    if all(status == "CANCELLED" for status in order_statuses):
        checkout.status = "CANCELLED"

    elif all(status == "DELIVERED" for status in order_statuses):
        checkout.status = "COMPLETED"

    elif "CANCELLED" in order_statuses:
        checkout.status = "PARTIALLY_CANCELLED"

    else:
        checkout.status = min(
            order_statuses,
            key = lambda status: STATUS_RANK.get(status, 0)
        )


def process_due_orders():
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=STATUS_DURATION_SECONDS)

    with SessionLocal() as db:
        try:
            due_orders = db.scalars(
                select(Order)
                .where(
                    Order.status.in_(list(STATUS_TRANSITIONS.keys())),
                    func.coalesce(
                        Order.updated_at,
                        Order.created_at
                    ) <= cutoff,
                )
                .order_by(Order.created_at)
                .limit(100)
                .with_for_update(skip_locked=True)
            ).all()

            updated_count = 0

            for order in due_orders:
                next_status = STATUS_TRANSITIONS.get(order.status)

                if not next_status:
                    continue

                order.status = next_status
                order.updated_at = now

                update_checkout_status(
                    db,
                    order.checkout_session_id
                )

                logger.info(
                    "Order %s status changed to %s",
                    order.id,
                    next_status,
                )

                updated_count += 1

            db.commit()

            if updated_count:
                logger.info(
                    "Updated %s order(s)",
                    updated_count
                )

        except Exception:
            db.rollback()
            logger.exception("Order simulator processing failed")


def run_simulator():
    logger.info("Order status simulator started")

    while True:
        try:
            process_due_orders()
        except Exception:
            logger.exception("Unexpected simulator error")

        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    run_simulator()
