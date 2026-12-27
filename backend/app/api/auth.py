from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.user import UserRegister, UserResponse
from app.schemas.auth import LoginRequest, TokenResponse

from app.models import User

from app.api.dependencies import get_current_user

from app.services.auth_service import register_user, authenticate_user, generate_user_token


router = APIRouter(
    prefix = "/api/auth",
    tags = ["Authentication"],
)


@router.post("/register", response_model = UserResponse, status_code = status.HTTP_201_CREATED)
def register( user_data: UserRegister, db: Session = Depends(get_db)):
    try:
        user = register_user(db, user_data)
        return user

    except ValueError as error:
        raise HTTPException(
            status_code = status.HTTP_409_CONFLICT,
            detail = str(error),
        )


@router.post("/login", response_model = TokenResponse)
def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(
        db,
        login_data.email,
        login_data.password,
    )

    if not user:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid email or password",
            headers = {"WWW-Authenticate": "Bearer"},
        )

    token = generate_user_token(user)

    return {
        "access_token": token,
        "token_type": "bearer",
    }

@router.get("/me", response_model=UserResponse)
def get_my_profile( current_user: User = Depends(get_current_user)):
    return current_user