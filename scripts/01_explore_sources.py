"""
01_explore_sources.py — Première collecte de données (exploration)

BUT : avant d'automatiser quoi que ce soit avec Fivetran, on regarde les données
"à la main" pour comprendre leur structure : quelles colonnes, quel pas de temps,
quelle unité, quelle licence.

Ce script :
  1. interroge 3 sources (prix, production, météo) pour la journée d'hier
  2. sauvegarde la réponse BRUTE en JSON  -> data/raw/*.json  (preuve de ce qu'on a reçu)
  3. sauvegarde une version TABULAIRE en CSV -> data/raw/*.csv (facile à ouvrir dans Excel)
  4. affiche un résumé dans le terminal

Lancer :  python scripts/01_explore_sources.py
"""

import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

# ---------------------------------------------------------------------------
# 1. PARAMÈTRES
# ---------------------------------------------------------------------------
ENERGY_CHARTS_URL = "https://api.energy-charts.info/v2"   # Fraunhofer ISE
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"  # météo

# On prend HIER : c'est une journée complète (aujourd'hui n'est pas terminé).
DAY = (date.today() - timedelta(days=1)).isoformat()

# Dossier de sortie : <racine du projet>/data/raw
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Energy-Charts limite à ~2 requêtes/minute pour /price -> on attend entre deux appels.
PAUSE_SECONDS = 35

HEADERS = {"User-Agent": "dutch-power-pulse/0.1 (portfolio data project)"}


# ---------------------------------------------------------------------------
# 2. FONCTIONS UTILITAIRES
# ---------------------------------------------------------------------------
def fetch_json(url: str, params: dict, name: str) -> dict:
    """Appelle une API, gère la limite de débit (HTTP 429), sauvegarde le JSON brut."""
    print(f"\n=== {name} ===")
    print(f"GET {url}  params={params}")

    response = requests.get(url, params=params, headers=HEADERS, timeout=60)

    # 429 = "trop de requêtes" : l'API nous dit combien de secondes attendre.
    if response.status_code == 429:
        wait = int(response.headers.get("Retry-After", 60))
        print(f"Limite atteinte, on attend {wait} s puis on réessaie…")
        time.sleep(wait)
        response = requests.get(url, params=params, headers=HEADERS, timeout=60)

    response.raise_for_status()  # stoppe le script si erreur (404, 500…)
    payload = response.json()

    raw_file = OUT_DIR / f"{name}_{DAY}.json"
    raw_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"JSON brut sauvegardé : {raw_file.name}")
    return payload


def energy_charts_to_df(payload: dict) -> pd.DataFrame:
    """Format v2 Energy-Charts : data = [ {timestamp, values: {serie: valeur}} , ... ]
    -> une ligne par timestamp, une colonne par série."""
    rows = []
    for record in payload.get("data", []):
        row = {"timestamp": record.get("timestamp")}
        row.update(record.get("values", {}))
        rows.append(row)
    return pd.DataFrame(rows)


def summarize(payload: dict, df: pd.DataFrame, name: str) -> None:
    """Affiche ce qu'il faut comprendre sur la donnée reçue."""
    print("Clés de la réponse :", list(payload.keys()))
    for key in ("unit", "resolution", "interval_minutes", "timezone", "license"):
        if key in payload:
            print(f"  {key:17}: {payload[key]}")
    print(f"Tableau : {df.shape[0]} lignes x {df.shape[1]} colonnes")
    print("Colonnes :", list(df.columns))
    print(df.head(5).to_string(index=False))

    csv_file = OUT_DIR / f"{name}_{DAY}.csv"
    df.to_csv(csv_file, index=False)
    print(f"CSV sauvegardé : {csv_file.name}")


# ---------------------------------------------------------------------------
# 3. COLLECTE
# ---------------------------------------------------------------------------
def main() -> None:
    print(f"Journée collectée : {DAY}")

    # A. PRIX day-ahead aux Pays-Bas (zone de marché "NL"), en EUR/MWh
    prices = fetch_json(f"{ENERGY_CHARTS_URL}/price",
                        {"bzn": "NL", "start": DAY, "end": DAY},
                        "energy_charts_price_nl")
    summarize(prices, energy_charts_to_df(prices), "energy_charts_price_nl")

    time.sleep(PAUSE_SECONDS)

    # B. PRODUCTION d'électricité par type (solaire, éolien, gaz…) aux Pays-Bas, en MW
    power = fetch_json(f"{ENERGY_CHARTS_URL}/public_power",
                       {"country": "nl", "start": DAY, "end": DAY},
                       "energy_charts_power_nl")
    summarize(power, energy_charts_to_df(power), "energy_charts_power_nl")

    # C. MÉTÉO à De Bilt (station de référence du KNMI, centre des Pays-Bas)
    weather = fetch_json(OPEN_METEO_URL,
                         {"latitude": 52.10, "longitude": 5.18,
                          "start_date": DAY, "end_date": DAY,
                          "hourly": "temperature_2m,cloud_cover,shortwave_radiation,wind_speed_10m",
                          "timezone": "UTC"},
                         "open_meteo_debilt")
    summarize(weather, pd.DataFrame(weather.get("hourly", {})), "open_meteo_debilt")

    print("\nTerminé ✅  Ouvre les fichiers du dossier data/raw pour explorer.")


if __name__ == "__main__":
    main()
