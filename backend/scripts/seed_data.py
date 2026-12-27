import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models import Restaurant, Dish


ROOT_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT_DIR / "dataset"


def load_json(filename):
    file_path = DATASET_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(f"{filename} must contain a JSON array")

    return data


def seed_restaurants(db: Session):
    restaurants_data = load_json("restaurants.json")

    restaurants = [
        Restaurant(
            id = item["id"],
            name = item["name"],
            city = item["city"],
            cuisine = item["cuisine"],
            description = item.get("description"),
            lat = item["lat"],
            lng = item["lng"],
            rating = item.get("rating"),
            open_hours = item.get("open_hours"),
            is_open = item["is_open"],
            price_band = item.get("price_band")
        )
        for item in restaurants_data
    ]

    db.add_all(restaurants)
    db.flush()

    print(f"Inserted {len(restaurants)} restaurants")

    return len(restaurants)


def seed_dishes(db: Session):
    dishes_data = load_json("dishes.json")

    restaurant_ids = {
        restaurant_id
        for (restaurant_id,) in db.query(Restaurant.id).all()
    }

    dishes = []

    for item in dishes_data:
        if item["restaurant_id"] not in restaurant_ids:
            raise ValueError(
                f"Unknown restaurant ID: {item['restaurant_id']}"
            )

        allergens = item.get("allergens", [])

        if not isinstance(allergens, list):
            raise ValueError(
                f"Allergens must be a list for dish {item['id']}"
            )

        dishes.append(
            Dish(
                id = item["id"],
                restaurant_id = item["restaurant_id"],
                name = item["name"],
                veg_type = item["veg_type"],
                jain_friendly = item["jain_friendly"],
                spice_level = item["spice_level"],
                allergens = allergens,
                price = item["price"],
                prep_minutes = item["prep_minutes"],
                rating = item.get("rating")
            )
        )

    db.add_all(dishes)

    print(f"Inserted {len(dishes)} dishes")

    return len(dishes)



def main():
    db = SessionLocal()

    try:
        if db.query(Restaurant).first() or db.query(Dish).first():
            raise RuntimeError(
                "Restaurant or dish data already exists. "
                "Refusing to insert duplicate records."
            )

        restaurant_count = seed_restaurants(db)
        dish_count = seed_dishes(db)

        db.commit()

        print("\nDataset ingestion completed!")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")

    except Exception as error:
        db.rollback()
        print(f"\nDataset ingestion failed: {error}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()