from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Numeric,
)

from sqlalchemy.orm import relationship

from app.database.connection import Base


class CheckoutSession(Base):
    __tablename__ = "checkout_sessions"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable = False,
        index = True,
    )

    status = Column(
        String(30),
        nullable = False,
        default = "PREVIEWED",
    )

    subtotal = Column(Numeric(10, 2), nullable = False)
    delivery_fee = Column(Numeric(10, 2), nullable = False)
    tax_amount = Column(Numeric(10, 2), nullable = False)
    total_amount = Column(Numeric(10, 2), nullable = False)

    created_at = Column(
        DateTime(timezone = True),
        default = lambda: datetime.now(timezone.utc),
        nullable = False,
    )

    orders = relationship(
        "Order",
        back_populates = "checkout_session",
    )
