"""
connector.py — Fivetran Connector SDK : Energy-Charts (Fraunhofer ISE)

Ce connecteur charge dans Snowflake (via Fivetran) :
  - les prix day-ahead de la zone NL        -> table PRICE_DAY_AHEAD
  - la production / consommation des Pays-Bas -> table PUBLIC_POWER

Principes :
  - INCRÉMENTAL : on mémorise (state) la dernière date chargée par table,
    et la synchro suivante repart de là (moins 1 jour de chevauchement).
  - BRUT (ELT) : on garde le timestamp exactement comme reçu ("...+01:00").
    La conversion en UTC se fera dans dbt.
  - FORMAT LONG : une ligne = (zone, horodatage, série, valeur).
    Si l'API ajoute une nouvelle série, le connecteur n'a pas besoin d'être modifié.

Tester en local :  fivetran debug --configuration configuration.json
"""

import json
import time
from datetime import date, timedelta

import requests
from fivetran_connector_sdk import Connector
from fivetran_connector_sdk import Logging as log
from fivetran_connector_sdk import Operations as op

# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------
BASE_URL = "https://api.energy-charts.info/v2"
HEADERS = {"User-Agent": "dutch-power-pulse/0.2 (Fivetran Connector SDK)"}
PAUSE_SECONDS = 35   # Energy-Charts limite /price à ~2 requêtes par minute
CHUNK_DAYS = 31      # nombre de jours demandés par requête
OVERLAP_DAYS = 1     # on recharge le dernier jour pour récupérer les corrections

# Un "flux" = un endpoint de l'API = une table dans Snowflake
STREAMS = {
    "price_day_ahead": {
        "endpoint": "price",
        "area_param": "bzn",           # nom du paramètre dans l'API
        "config_key": "bidding_zone",  # clé à lire dans configuration.json
        "days_ahead": 1,               # les prix de demain sont publiés vers midi
    },
    "public_power": {
        "endpoint": "public_power",
        "area_param": "country",
        "config_key": "country",
        "days_ahead": 0,
    },
}

COLUMNS = {
    "area": "STRING",       # NL / nl
    "timestamp": "STRING",  # gardé tel quel, avec le décalage horaire
    "series": "STRING",     # day_ahead_price, solar, wind_onshore, load…
    "value": "FLOAT",
    "unit": "STRING",       # unité annoncée par l'API pour la réponse
}


# ---------------------------------------------------------------------------
# 1. SCHEMA : décrit les tables que le connecteur va remplir
# ---------------------------------------------------------------------------
def schema(configuration: dict):
    return [
        {
            "table": table_name,
            "primary_key": ["area", "timestamp", "series"],  # identifie une ligne de façon unique
            "columns": COLUMNS,
        }
        for table_name in STREAMS
    ]


# ---------------------------------------------------------------------------
# 2. APPEL D'API avec gestion de la limite de débit
# ---------------------------------------------------------------------------
def fetch(endpoint: str, params: dict) -> dict:
    url = f"{BASE_URL}/{endpoint}"
    for attempt in range(1, 4):  # 3 essais maximum
        response = requests.get(url, params=params, headers=HEADERS, timeout=60)

        if response.status_code == 429:  # trop de requêtes
            wait = int(response.headers.get("Retry-After", 60))
            log.warning(f"Limite atteinte (essai {attempt}), pause de {wait} s")
            time.sleep(wait)
            continue

        if response.status_code == 404:  # pas encore de données (ex. prix de demain)
            log.info(f"Aucune donnée pour {endpoint} {params}")
            return {}

        response.raise_for_status()
        return response.json()

    raise RuntimeError(f"Échec après 3 essais : {url} {params}")


# ---------------------------------------------------------------------------
# 3. UPDATE : appelé par Fivetran à chaque synchronisation
# ---------------------------------------------------------------------------
def update(configuration: dict, state: dict):
    first_start = date.fromisoformat(configuration["start_date"])
    today = date.today()
    first_request = True

    for table_name, stream in STREAMS.items():
        area = configuration[stream["config_key"]]

        # Où reprendre ? Au cursor sauvegardé (moins le chevauchement), sinon au start_date
        cursor = state.get(table_name)
        if cursor:
            start = date.fromisoformat(cursor) - timedelta(days=OVERLAP_DAYS)
        else:
            start = first_start
        last_day = today + timedelta(days=stream["days_ahead"])

        log.info(f"{table_name} : chargement de {start} à {last_day}")

        while start <= last_day:
            end = min(start + timedelta(days=CHUNK_DAYS - 1), last_day)

            if not first_request:
                time.sleep(PAUSE_SECONDS)
            first_request = False

            payload = fetch(
                stream["endpoint"],
                {stream["area_param"]: area, "start": start.isoformat(), "end": end.isoformat()},
            )
            default_unit = payload.get("unit")
            units = {s["id"]: s.get("unit", default_unit) for s in payload.get("series", [])}

            # Aplatir : 1 enregistrement API (timestamp + plusieurs séries) -> plusieurs lignes
            rows = 0
            for record in payload.get("data", []):
                for series, value in (record.get("values") or {}).items():
                    op.upsert(
                        table=table_name,
                        data={
                            "area": area,
                            "timestamp": record.get("timestamp"),
                            "series": series,
                            "value": value,
                            "unit": units.get(series, default_unit),
                        },
                    )
                    rows += 1

            log.info(f"{table_name} : {start} -> {end} : {rows} lignes")

            # Sauvegarder la progression : si la synchro plante ensuite, on repart d'ici
            state[table_name] = end.isoformat()
            op.checkpoint(state)

            start = end + timedelta(days=1)


# ---------------------------------------------------------------------------
# 4. POINT D'ENTRÉE
# ---------------------------------------------------------------------------
connector = Connector(update=update, schema=schema)

if __name__ == "__main__":
    with open("configuration.json", "r", encoding="utf-8") as f:
        configuration = json.load(f)
    connector.debug(configuration=configuration)
