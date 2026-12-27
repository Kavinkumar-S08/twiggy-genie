from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.api.dependencies import get_current_user
from app.models import User

from app.schemas.cart import (
    AddToCartRequest,
    UpdateCartItemRequest,
    CartResponse,
)

from app.services.cart_service import (
    add_item_to_cart,
    get_cart,
    update_cart_item,
    remove_cart_item,
    clear_cart,
)


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"],
)



@router.post("/items", response_model=CartResponse)
def add_item(
    request: AddToCartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return add_item_to_cart(
            db=db,
            user_id=current_user.id,
            dish_id=request.dish_id,
            quantity=request.quantity,
            session_allergens=request.session_allergens,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))



@router.get("", response_model = CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_cart(db, current_user.id)


@router.patch("/items/{item_id}", response_model = CartResponse)
def update_item(
    item_id: int,
    request: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return update_cart_item(
            db,
            current_user.id,
            item_id,
            request.quantity,
        )
    except ValueError as error:
        raise HTTPException(status_code = 404, detail = str(error))


@router.delete("/items/{item_id}", response_model = CartResponse)
def remove_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return remove_cart_item(
            db,
            current_user.id,
            item_id,
        )
    except ValueError as error:
        raise HTTPException(status_code = 404, detail = str(error))


@router.delete("", response_model = CartResponse)
def empty_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return clear_cart(db, current_user.id)
