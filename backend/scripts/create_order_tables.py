from app.database.connection import engine, Base

from app.models import (
    User,
    UserProfile,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
)

Base.metadata.create_all(bind=engine)

print("Order tables created successfully!")