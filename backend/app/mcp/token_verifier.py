from mcp.server.auth.provider import AccessToken, TokenVerifier

from app.core.jwt import decode_access_token
from app.database.connection import SessionLocal
from app.models import User


class TwiggyTokenVerifier(TokenVerifier):

    async def verify_token(self, token: str) -> AccessToken | None:

        payload = decode_access_token(token)

        if not payload:
            return None

        user_id = payload.get("sub")

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            return None

        db = SessionLocal()

        try:
            user = (
                db.query(User)
                .filter(
                    User.id == user_id,
                    User.is_active.is_(True)
                )
                .first()
            )

            if not user:
                return None

            return AccessToken(
                token = token,
                client_id = f"twiggy-user-{user.id}",
                subject = str(user.id),
                scopes = [],
                expires_at = payload.get("exp"),
                claims = payload
            )

        finally:
            db.close()
