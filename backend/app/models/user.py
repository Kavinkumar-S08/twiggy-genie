
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Numeric, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key = True, index = True)
    email = Column(String(255), unique = True, nullable = False, index = True)
    hashed_password = Column(String(255), nullable = False)
    is_active = Column(Boolean, default = True, nullable = False)
    created_at = Column(DateTime(timezone = True), server_default = func.now())

    profile = relationship(
        "UserProfile",
        back_populates = "user",
        uselist = False,
        cascade = "all, delete-orphan"
    )

    cart = relationship(
        "Cart",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key = True, index = True)
    user_id = Column(Integer, ForeignKey("users.id"), unique = True, nullable = False)

    full_name = Column(String(150))
    address = Column(String(500))
    city = Column(String(100), nullable = False)

    diet = Column(String(20), nullable = False)
    allergens = Column(JSON, default=list, nullable = False)
    default_budget = Column(Numeric(10, 2), default=500, nullable = False)

    user = relationship("User", back_populates = "profile")
