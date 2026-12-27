from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.api.dependencies import get_current_user

from app.schemas.order import (
    OrderResponse,
    OrderListResponse,
    CheckoutTrackingResponse,
)

from app.services.order_service import (
    get_user_orders,
    get_order_by_id,
    get_checkout_tracking,
    cancel_order,
)


router = APIRouter(
    prefix = "/api",
    tags = ["Orders"],
)


@router.get(
    "/orders",
    response_model = OrderListResponse,
)
def list_orders(
    skip: int = Query(0, ge = 0),
    limit: int = Query(20, ge = 1, le = 100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_user_orders(
        db = db,
        user_id = current_user.id,
        skip = skip,
        limit = limit,
    )


@router.get(
    "/orders/{order_id}",
    response_model = OrderResponse,
)
def retrieve_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return get_order_by_id(
            db = db,
            user_id = current_user.id,
            order_id = order_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = str(error),
        )


@router.get(
    "/checkout/{checkout_session_id}",
    response_model = CheckoutTrackingResponse,
)
def retrieve_checkout(
    checkout_session_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    try:
        return get_checkout_tracking(
            db = db,
            user_id = current_user.id,
            checkout_session_id = checkout_session_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = str(error),
        )


@router.post("/orders/{order_id}/cancel")
def cancel_order_endpoint(order_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return cancel_order(
            db=db,
            user_id=current_user.id,
            order_id=order_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
