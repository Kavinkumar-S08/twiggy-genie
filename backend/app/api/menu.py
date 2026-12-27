from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.api.dependencies import get_current_user
from app.models import User
from app.schemas.menu import MenuResponse
from app.services.menu_service import get_restaurant_menu


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menus"],
)


@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
def get_menu(
    restaurant_id: str,
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None,
    allergens: list[str] | None = Query(default=None),
    session_allergens: list[str] | None = Query(default=None),
    max_price: float | None = Query(default=None, ge=0),
    spice_level: int | None = Query(default=None, ge=0, le=5),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile_allergens = (
        current_user.profile.allergens
        if current_user.profile
        else []
    )

    effective_allergens = sorted({
        allergen.strip().lower()
        for allergen in (
            (profile_allergens or [])
            + (allergens or [])
            + (session_allergens or [])
        )
        if allergen and allergen.strip()
    })

    menu = get_restaurant_menu(
        db=db,
        restaurant_id=restaurant_id,
        diet=diet,
        allergens=effective_allergens,
        max_price=max_price,
        spice_level=spice_level,
        min_rating=min_rating,
        search=search,
        limit=limit,
        offset=offset,
    )

    if menu is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return menu