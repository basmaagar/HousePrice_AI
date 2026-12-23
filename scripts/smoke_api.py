"""Smoke test de l'API en fonctionnement (uvicorn ou conteneur Docker).

Usage : python scripts/smoke_api.py http://127.0.0.1:8000 results/atelier9/api_smoke.json
"""
import json
import sys
import time
from pathlib import Path

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "results/atelier9/api_smoke.json")

CASES = [
    ("description complète",
     "Maison à Maarif de 120 m², 3 chambres, 2 salles de bain, 10 ans, à 5,5 km du centre."),
    ("description incomplète", "Appartement de 75 m² à Maarif avec 2 chambres."),
    ("quartier inconnu",
     "Maison de 180 m² à Anfa, 4 chambres, 3 salles de bain, 12 ans, à 3 km du centre."),
    ("distance négative",
     "Maison à Maarif de 120 m², 3 chambres, 2 salles de bain, 10 ans, à -3 km du centre."),
]


def wait_for_health(timeout: float = 120) -> dict:
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(f"{BASE}/health", timeout=5)
            if r.status_code == 200:
                return {"status_code": 200, "body": r.json(),
                        "attente_s": round(time.time() - start, 1)}
        except requests.exceptions.RequestException:
            pass
        time.sleep(2)
    return {"status_code": None, "body": "le service ne répond pas", "attente_s": timeout}


def main() -> None:
    report = {"base_url": BASE, "health": wait_for_health(), "estimate": []}
    print(f"GET {BASE}/health -> {report['health']['status_code']} {report['health']['body']}")
    if report["health"]["status_code"] == 200:
        for label, message in CASES:
            t0 = time.perf_counter()
            r = requests.post(f"{BASE}/estimate", json={"message": message}, timeout=400)
            seconds = round(time.perf_counter() - t0, 2)
            try:
                body = r.json()
            except ValueError:
                body = r.text
            report["estimate"].append({"cas": label, "message": message,
                                       "status_code": r.status_code, "secondes": seconds,
                                       "body": body})
            print(f"\nPOST /estimate ({label}) -> {r.status_code} en {seconds} s")
            print(json.dumps(body, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
