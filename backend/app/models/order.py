from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Numeric,
    Text,
)

from sqlalchemy.orm import relationship

from app.database.connection import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key = True, index = True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable = False,
        index = True,
    )

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable = False,
    )

    status = Column(
        String(30),
        nullable = False,
        default = "PLACED",
    )

    total_amount = Column(
        Numeric(10, 2),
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

    checkout_session_id = Column(
        Integer,
        ForeignKey("checkout_sessions.id"),
        nullable = False,
        index = True,
    )
    
    items = relationship(
        "OrderItem",
        back_populates = "order",
        cascade = "all, delete-orphan",
    )

    checkout_session = relationship(
        "CheckoutSession",
        back_populates = "orders",
    )

    


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key = True, index = True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete = "CASCADE"),
        nullable = False,
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable = False,
    )

    dish_name = Column(String(255), nullable = False)

    quantity = Column(Integer, nullable = False)

    unit_price = Column(
        Numeric(10, 2),
        nullable = False,
    )

    subtotal = Column(
        Numeric(10, 2),
        nullable = False,
    )

    order = relationship("Order", back_populates = "items")


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(Integer, primary_key = True, index = True)

    confirmation_id = Column(
        String(64),
        unique = True,
        nullable = False,
        index = True,
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable = False,
        index = True,
    )

    cart_fingerprint = Column(
        String(64),
        nullable = False,
    )

    total_amount = Column(
        Numeric(10, 2),
        nullable = False,
    )

    expires_at = Column(
        DateTime(timezone = True),
        nullable = False,
    )

    used_at = Column(
        DateTime(timezone = True),
        nullable = True,
    )

    checkout_session_id = Column(
        Integer,
        ForeignKey("checkout_sessions.id"),
        nullable = False,
        index = True,
    )

    created_at = Column(
        DateTime(timezone = True),
        default = lambda: datetime.now(timezone.utc),
        nullable = False,
    )

    checkout_session = relationship("CheckoutSession")
