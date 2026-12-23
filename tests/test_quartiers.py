"""Ajout (étape 3) : la liste des quartiers du schéma doit être celle du vrai modèle."""
from pathlib import Path
from typing import get_args

import joblib
import pytest

from app.schemas import HouseFeatures

MODEL_PATH = Path("models/model.joblib")


def quartiers_du_schema() -> set[str]:
    """Lit les valeurs autorisées dans l'annotation Literal[...] | None du champ neighborhood."""
    annotation = HouseFeatures.model_fields["neighborhood"].annotation
    valeurs = set()
    for membre in get_args(annotation):
        valeurs.update(v for v in get_args(membre) if isinstance(v, str))
    return valeurs


def test_quartiers_du_schema_correspondent_au_modele():
    if not MODEL_PATH.exists():
        pytest.skip("models/model.joblib absent : fichier suivi par DVC, non versionné dans Git")
    model = joblib.load(MODEL_PATH)
    encoder = model.named_steps["preprocessor"].named_transformers_["cat"].named_steps["onehot"]
    assert quartiers_du_schema() == {str(q) for q in encoder.categories_[0]}


@pytest.mark.parametrize("ecrit, attendu", [("maarif", "Maarif"), ("  AIN SEBAA ", "Ain Sebaa")])
def test_quartier_connu_mal_ecrit_est_normalise(ecrit, attendu):
    features = HouseFeatures.model_validate({"neighborhood": ecrit})
    assert features.neighborhood == attendu
