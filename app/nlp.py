import os
import requests

from app.schemas import HouseFeatures

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"
# Température utilisée pour l'extraction (0 par défaut, modifiable pour l'exercice 4).
TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0"))


def extract_raw_features(message: str, temperature: float | None = None) -> str:
    prompt = f"""
Tu es un assistant immobilier.
Extrais uniquement les informations présentes dans le message.
Retourne un JSON avec les champs :
area_m2, bedrooms, bathrooms, age_years,
distance_center_km, neighborhood.
N'invente aucune valeur. Si une information manque, indique null.
Message : {message}
"""
    payload = {
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "format": "json",
        "options": {"temperature": TEMPERATURE if temperature is None else temperature},
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
    except requests.exceptions.ConnectionError as error:
        raise ConnectionError(
            "Impossible de joindre Ollama sur http://localhost:11434. "
            "Vérifiez qu'Ollama est démarré (commande : ollama serve ou ollama list)."
        ) from error
    except requests.exceptions.Timeout as error:
        raise TimeoutError("Ollama n'a pas répondu en moins de 120 secondes.") from error
    response.raise_for_status()
    return response.json()["message"]["content"]


def extract_features(message: str) -> HouseFeatures:
    raw = extract_raw_features(message)
    return HouseFeatures.model_validate_json(raw)


if __name__ == "__main__":
    text = ("Maison à Maarif de 120 m2, 3 chambres, 2 salles de bain, "
            "10 ans, à 5.5 km du centre.")
    print(extract_raw_features(text))
