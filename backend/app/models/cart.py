from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Cart(Base):
    __tablename__ = "carts"
    id = Column(Integer, primary_key = True, index = True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique = True,
        nullable = False,
    )

    created_at = Column(
        DateTime(timezone = True),
        default = lambda: datetime.now(timezone.utc),
        nullable = False,
    )

    updated_at = Column(
        DateTime(timezone = True),
        default = lambda: datetime.now(timezone.utc),
        onupdate = lambda: datetime.now(timezone.utc),
        nullable = False,
    )

    user = relationship("User", back_populates="cart")

    items = relationship(
        "CartItem",
        back_populates = "cart",
        cascade = "all, delete-orphan",
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key = True, index = True)

    cart_id = Column(
        Integer,
        ForeignKey("carts.id", ondelete = "CASCADE"),
        nullable = False,
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable = False,
    )

    quantity = Column(Integer, nullable = False, default = 1)

    cart = relationship("Cart", back_populates = "items")

    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="uq_cart_dish",
        ),
    )
