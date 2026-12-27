from sqlalchemy.orm import Session

from app.models import User, UserProfile
from app.core.security import hash_password, verify_password
from app.core.jwt import create_access_token


def register_user(db: Session, user_data):
    existing_user = (
        db.query(User)
        .filter(User.email == user_data.email)
        .first()
    )

    if existing_user:
        raise ValueError("Email already registered")

    new_user = User(
        email = user_data.email,
        hashed_password = hash_password(user_data.password),
    )

    profile = UserProfile(
        full_name = user_data.full_name,
        address = user_data.address,
        city = user_data.city,
        diet = user_data.diet,
        allergens = user_data.allergens,
        default_budget = user_data.default_budget,
    )

    new_user.profile = profile

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except Exception:
        db.rollback()
        raise


def authenticate_user(db: Session, email: str, password: str):
    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if not user or not verify_password(password, user.hashed_password):
        return None

    if not user.is_active:
        return None

    return user


def generate_user_token(user: User) -> str:
    return create_access_token(user.id)