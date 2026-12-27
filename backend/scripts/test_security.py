
from app.core.security import hash_password, verify_password
from app.core.jwt import create_access_token, decode_access_token


password = "TwiggyTest@123"

hashed_password = hash_password(password)

print("Password hashing:", hashed_password != password)
print("Password verification:", verify_password(password, hashed_password))

token = create_access_token(1)

print("JWT generated:", bool(token))

decoded = decode_access_token(token)

print("JWT verification:", decoded is not None)
print("Authenticated user ID:", decoded["sub"] if decoded else None)