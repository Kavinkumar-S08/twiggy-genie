from app.database.connection import Base, engine
from app.models import User, UserProfile

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")