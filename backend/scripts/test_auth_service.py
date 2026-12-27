
from app.database.connection import SessionLocal
from app.schemas.user import UserRegister
from app.services.auth_service import (
    register_user,
    authenticate_user,
    generate_user_token,
)

db = SessionLocal()

try:
    user_data = UserRegister(
        email = "testuser@twiggy.com",
        password = "TestPassword123",
        full_name = "Test User",
        address = "Coimbatore",
        city = "Coimbatore",
        diet = "veg",
        allergens = ["peanuts"],
        default_budget = 500,
    )

    user = register_user(db, user_data)
    print("Registration successful:", user.id)

    authenticated_user = authenticate_user(
        db,
        "testuser@twiggy.com",
        "TestPassword123",
    )

    assert authenticated_user is not None
    print("Authentication successful")

    token = generate_user_token(authenticated_user)
    assert token
    print("JWT generated successfully")

finally:
    db.close()