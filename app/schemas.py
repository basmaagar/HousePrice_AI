from typing import ClassVar, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Quartiers réellement présents dans data/raw/house_prices.csv et appris par le
# OneHotEncoder du modèle (vérifié par tests/test_quartiers.py).
Neighborhood = Literal["Ain Sebaa", "Centre", "Maarif", "Sidi Maarouf"]


class HouseFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")

    NEIGHBORHOODS: ClassVar[tuple[str, ...]] = get_args(Neighborhood)

    area_m2: float | None = Field(default=None, gt=0)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: int | None = Field(default=None, ge=0, le=20)
    age_years: float | None = Field(default=None, ge=0, le=200)
    distance_center_km: float | None = Field(default=None, ge=0)
    neighborhood: Neighborhood | None = None

    @field_validator("neighborhood", mode="before")
    @classmethod
    def normaliser_quartier(cls, value):
        """« maarif » ou «  Maarif  » deviennent « Maarif » ; un quartier inconnu reste refusé."""
        if isinstance(value, str):
            texte = " ".join(value.split()).casefold()
            for quartier in cls.NEIGHBORHOODS:
                if quartier.casefold() == texte:
                    return quartier
        return value
