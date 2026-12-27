from app.schemas.user import UserRegister
from app.schemas.auth import LoginRequest
from app.schemas.evaluation import EvaluationTokenRequest


user = UserRegister(
    email = "test@example.com",
    password = "TwiggyTest@123",
    full_name = "Test User",
    address = "123 Test Street",
    city = "Chennai",
    diet = "veg",
    allergens = ["peanuts"],
    default_budget = 300
)

print("User schema:", user.model_dump())

login = LoginRequest(
    email = "test@example.com",
    password = "TwiggyTest@123"
)

print("Login schema:", login.model_dump())

evaluation = EvaluationTokenRequest(
    diet = "jain",
    allergens = ["peanuts"],
    city = "Mumbai",
    budget = 500
)

print("Evaluation schema:", evaluation.model_dump())
print("All schema tests passed!")
