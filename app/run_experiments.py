"""Exécute toutes les expériences de l'atelier 8 et enregistre les résultats.

Usage (depuis la racine du projet, Ollama démarré) :
    python -m app.run_experiments
Résultat : results/atelier8_resultats.json et results/atelier8_resultats.txt
"""
import json
import platform
import subprocess
import time
from pathlib import Path

import joblib
import pandas as pd
import requests
from pydantic import ValidationError

from app import nlp
from app.schemas import HouseFeatures

OUT = Path("results")
OUT.mkdir(exist_ok=True)
REQUIRED = ["area_m2", "bedrooms", "bathrooms", "age_years", "distance_center_km", "neighborhood"]
model = joblib.load("models/model.joblib")
log_lines = []


def log(*args):
    text = " ".join(str(a) for a in args)
    print(text)
    log_lines.append(text)


def run_case(label, message, temperature=0.0):
    rec = {"label": label, "message": message, "temperature": temperature}
    t0 = time.perf_counter()
    try:
        raw = nlp.extract_raw_features(message, temperature=temperature)
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}", seconds=round(time.perf_counter() - t0, 2))
        log(f"[{label}] ERREUR LLM : {rec['error']}")
        return rec
    rec["seconds"] = round(time.perf_counter() - t0, 2)
    rec["raw_json"] = raw
    log(f"\n[{label}] T={temperature} ({rec['seconds']} s)\n  Message : {message}\n  JSON brut : {raw}")
    try:
        feats = HouseFeatures.model_validate_json(raw)
        values = feats.model_dump()
        rec["validated"] = values
        missing = [k for k in REQUIRED if values.get(k) is None]
        rec["missing"] = missing
        if missing:
            log(f"  Validé, champs manquants : {', '.join(missing)} -> pas de prédiction")
        else:
            pred = float(model.predict(pd.DataFrame([values], columns=REQUIRED))[0])
            rec["prediction_mad"] = round(pred, 2)
            log(f"  Validé : {values}\n  Prix estimé : {pred:,.2f} MAD")
    except ValidationError as e:
        rec["validation_error"] = str(e)
        log(f"  REJETÉ par Pydantic :\n{e}")
    return rec


results = {"environment": {"python": platform.python_version(), "os": platform.platform()}}
try:
    results["environment"]["ollama_list"] = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=30).stdout
    results["environment"]["ollama_version"] = subprocess.run(["ollama", "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
except Exception as e:
    results["environment"]["ollama_list"] = f"indisponible : {e}"
log("=== ollama list ===\n" + str(results["environment"].get("ollama_list")))

# Étape 1 : premier appel
log("\n=== Étape 1 : premier appel ===")
t0 = time.perf_counter()
try:
    r = requests.post(nlp.OLLAMA_URL, json={"model": nlp.MODEL_NAME, "stream": False,
        "messages": [{"role": "user", "content": "Explique en une phrase ce qu'est un logement immobilier."}]}, timeout=120)
    r.raise_for_status()
    results["step1"] = {"answer": r.json()["message"]["content"], "seconds": round(time.perf_counter() - t0, 2)}
    log(results["step1"]["answer"], f"({results['step1']['seconds']} s)")
except Exception as e:
    results["step1"] = {"error": str(e)}
    log("ERREUR :", e)
    log("Ollama ne répond pas : démarrez-le puis relancez ce script.")
    (OUT / "atelier8_resultats.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    raise SystemExit(1)

log("\n=== Étape 2 / 4 : exemple du sujet ===")
results["step2"] = run_case("exemple_sujet", "Maison à Maarif de 120 m2, 3 chambres, 2 salles de bain, 10 ans, à 5.5 km du centre.")
results["step2_long"] = run_case("exemple_2_1", "Je cherche une maison à Maarif de 120 m², avec 3 chambres et 2 salles de bain. Elle a 10 ans et se trouve à 5,5 km du centre-ville.")

log("\n=== Exercice 1 : formulations ===")
results["ex1"] = [
    run_case("A", "Maison à Maarif, 120 m², 3 chambres, 2 salles de bain, 10 ans, à 5,5 km du centre."),
    run_case("B", "Je souhaite acheter à Maarif une maison de 120 mètres carrés, comprenant trois chambres et deux salles de bain. Elle a dix ans et se situe à cinq kilomètres et demi du centre."),
]
log("\n=== Exercice 2 : informations manquantes ===")
results["ex2"] = [
    run_case("manque_1", "Je cherche un appartement de 90 m² avec deux chambres à Casablanca."),
    run_case("manque_2", "Je cherche une grande maison familiale dans un quartier calme."),
]
log("\n=== Exercice 3 : valeurs incohérentes ===")
results["ex3"] = [
    run_case("surface_negative", "Maison à Maarif de -50 m², 3 chambres, 2 salles de bain, 10 ans, à 5 km du centre."),
    run_case("chambres_negatives", "Maison à Maarif de 120 m², -2 chambres, 2 salles de bain, 10 ans, à 5 km du centre."),
    run_case("distance_negative", "Maison à Maarif de 120 m², 3 chambres, 2 salles de bain, 10 ans, à -3 km du centre."),
]
log("\n=== Exercice 4 : température ===")
msg = "Je souhaite acheter à Maarif une maison de 120 mètres carrés, comprenant trois chambres et deux salles de bain. Elle a dix ans et se situe à cinq kilomètres et demi du centre."
results["ex4"] = {"message": msg,
                  "t0": [run_case(f"T0_essai{i}", msg, 0.0) for i in range(1, 6)],
                  "t1": [run_case(f"T1_essai{i}", msg, 1.0) for i in range(1, 6)]}

(OUT / "atelier8_resultats.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "atelier8_resultats.txt").write_text("\n".join(log_lines), encoding="utf-8")
log("\nRésultats enregistrés dans results/atelier8_resultats.json et .txt")
