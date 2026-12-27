
from sqlalchemy import Column, String, Float, Integer, Boolean
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(10), primary_key = True, index = True)

    name = Column(String(200), nullable = False)
    city = Column(String(100), nullable = False, index = True)
    cuisine = Column(String(100), nullable = False)
    description = Column(String(1000))

    lat = Column(Float, nullable = False)
    lng = Column(Float, nullable = False)

    rating = Column(Float)
    open_hours = Column(String(100))
    is_open = Column(Boolean, default = True, nullable = False)

    price_band = Column(Integer)

    dishes = relationship(
        "Dish",
        back_populates = "restaurant"
    )