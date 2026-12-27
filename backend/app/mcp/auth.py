from fastapi import HTTPException, status

from app.core.jwt import decode_access_token
from app.database.connection import SessionLocal
from app.models import User


def authenticate_mcp_user(token: str) -> int:
    payload = decode_access_token(token)

    if not payload:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid or expired MCP token"
        )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid token payload"
        )

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid user identity"
        )

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.id == user_id,
            User.is_active.is_(True)
        ).first()

        if not user:
            raise HTTPException(
                status_code = status.HTTP_401_UNAUTHORIZED,
                detail = "User not found or inactive"
            )

        return user.id

    finally:
        db.close()
