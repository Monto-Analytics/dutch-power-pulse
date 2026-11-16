# ⚡ Dutch Power Pulse

**When is electricity cheapest — and greenest — in the Netherlands, and why?**

An end-to-end analytics engineering project on real, daily-updated Dutch electricity market data.

## Business question

Dutch day-ahead electricity prices change every 15 minutes and can even turn negative on sunny, windy days.
Households and companies on dynamic contracts (EV charging operators, energy suppliers, industry, battery owners)
can save money by shifting consumption to the right moments. This project answers:

- At what time of day is electricity cheapest, on average and by season?
- How often are prices negative, and when?
- How much do solar and wind production drive prices down?
- How much does an EV driver save by charging at the optimal window instead of 18:00?

## Stack

```
Energy-Charts API ┐
Open-Meteo API    ├─► Fivetran (Connector SDK, Python) ─► Snowflake ─► dbt ─► Power BI
ENTSO-E API       ┘
                     GitHub: code, version control, CI
```

| Layer | Tool |
|---|---|
| Extract & Load | Fivetran Connector SDK (Python) |
| Warehouse | Snowflake |
| Transform & test | dbt |
| Visualise | Power BI |
| Version control / CI | GitHub, GitHub Actions |

## Data sources

See [docs/data_sources.md](docs/data_sources.md).

## Repository structure

```
dutch-power-pulse/
├── scripts/       # exploration scripts (step 1: understand the data)
├── connector/     # Fivetran Connector SDK (coming)
├── dbt/           # dbt project (coming)
├── powerbi/       # dashboard + screenshots (coming)
├── docs/          # data sources, architecture, decisions
└── data/raw/      # local samples only — not committed
```

## Status

- [x] Project scoping and data sources
- [ ] Data exploration (`scripts/01_explore_sources.py`)
- [ ] Fivetran custom connector → Snowflake
- [ ] dbt models + tests
- [ ] Power BI dashboard

## Run the exploration script

```bash
conda create -n powerpulse python=3.11 -y
conda activate powerpulse
pip install -r requirements.txt
python scripts/01_explore_sources.py
```

## Data attribution

- Electricity prices and production: [Energy-Charts](https://energy-charts.info) — Fraunhofer ISE (license per dataset, see `license` field)
- Weather: [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0)
- ENTSO-E Transparency Platform (planned)

---
Built by Kadjo Kouassi · Monto Analytics
