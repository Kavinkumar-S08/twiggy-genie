from app.database.connection import engine, Base

# Import all models so SQLAlchemy registers their tables.
from app.models import (
    User,
    UserProfile,
    Restaurant,
    Dish,
    Cart,
    CartItem,
)

Base.metadata.create_all(bind=engine)

print("Cart tables created successfully!")