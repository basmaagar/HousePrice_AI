from pydantic import ValidationError

from app.schemas import HouseFeatures

good = {
    "area_m2": 120, "bedrooms": 3, "bathrooms": 2,
    "age_years": 10, "distance_center_km": 5.5,
    "neighborhood": "Maarif"
}
print(HouseFeatures.model_validate(good))

bad = {**good, "area_m2": -50}
try:
    HouseFeatures.model_validate(bad)
except ValidationError as error:
    print("Données rejetées :")
    print(error)
