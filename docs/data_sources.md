# Sources de données

| # | Source | Données | Pourquoi on en a besoin | Accès | Licence |
|---|---|---|---|---|---|
| 1 | **Energy-Charts** (Fraunhofer ISE, institut de recherche) | Prix day-ahead NL (EUR/MWh, pas de 15 min) | C'est **la variable qu'on veut expliquer** : quand l'électricité est chère ou bon marché | API publique, sans clé — `https://api.energy-charts.info/v2/price?bzn=NL` | Licence indiquée par zone dans le champ `license` de la réponse → **à vérifier pour NL** |
| 2 | **Energy-Charts** | Production par type aux Pays-Bas (solaire, éolien, gaz, charbon…, en MW) | Explique **pourquoi** le prix bouge : beaucoup de solaire/éolien → prix bas | `https://api.energy-charts.info/v2/public_power?country=nl` | CC BY 4.0 — attribution « energy-charts.info » |
| 3 | **Open-Meteo** | Météo horaire (température, nuages, rayonnement solaire, vent) à De Bilt | La météo **précède** la production : soleil → solaire, vent → éolien, froid → consommation | API publique, sans clé — `https://api.open-meteo.com/v1/forecast` | CC BY 4.0 — attribution « Open-Meteo.com » |
| 4 | **ENTSO-E Transparency Platform** (réseau européen des gestionnaires de réseau) | Prix, production, consommation réelle et prévue | Source **officielle** européenne ; ajoute la **consommation** (demande) | API avec token (ticket #9478732 en cours) | Données publiques ENTSO-E |
| 5 | **Seeds dbt** (CSV dans le repo) | Facteurs d'émission CO₂ par type de production, jours fériés NL | Calculer l'intensité carbone et distinguer jours ouvrés / fériés | Fichiers créés par nous | — |

## Rôle de chaque donnée dans l'analyse

```
Météo (cause)  ──►  Production par type (mécanisme)  ──►  Prix (résultat)
                                         ▲
                     Consommation (ENTSO-E) ─┘
```

## Règles

- Toujours garder la réponse **brute** (JSON) avant transformation → traçabilité.
- Tous les horodatages sont stockés en **UTC**, convertis en `Europe/Amsterdam` seulement dans dbt.
- Citer les sources dans le README et dans le dashboard Power BI (obligation des licences CC BY).
