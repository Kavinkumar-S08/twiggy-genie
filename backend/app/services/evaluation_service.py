import uuid

from sqlalchemy.orm import Session

from app.models import User, UserProfile
from app.core.security import hash_password
from app.core.jwt import create_access_token


def create_evaluation_user(db: Session, evaluation_data):
    unique_email = f"eval_{uuid.uuid4().hex}@twiggy.com"

    random_password = uuid.uuid4().hex

    new_user = User(
        email = unique_email,
        hashed_password = hash_password(random_password),
    )

    profile = UserProfile(
        full_name = None,
        address = None,
        city = evaluation_data.city,
        diet = evaluation_data.diet,
        allergens = evaluation_data.allergens,
        default_budget = evaluation_data.budget,
    )

    new_user.profile = profile

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        token = create_access_token(new_user.id)

        return token

    except Exception:
        db.rollback()
        raise