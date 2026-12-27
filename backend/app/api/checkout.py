from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.api.dependencies import get_current_user
from app.schemas.checkout import (
    CheckoutPreviewRequest,
    CheckoutPlaceRequest,
    CheckoutPreviewResponse,
)
from app.services.checkout_service import preview_checkout, place_checkout


router = APIRouter(
    prefix="/api/checkout",
    tags=["Checkout"],
)


@router.post(
    "/preview",
    response_model=CheckoutPreviewResponse,
    status_code=status.HTTP_200_OK,
)
def create_checkout_preview(
    request: CheckoutPreviewRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return preview_checkout(
            db=db,
            user=current_user,
            session_allergens=request.session_allergens,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create checkout preview.",
        )


@router.post("/place")
def place_checkout_order(
    request: CheckoutPlaceRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return place_checkout(
            db=db,
            user=current_user,
            confirmation_id=request.confirmation_id,
            session_allergens=request.session_allergens,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to place your checkout.",
        )