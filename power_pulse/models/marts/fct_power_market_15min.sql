{{ config(materialized='table') }}

with power as (
    select * from {{ ref('stg_public_power') }}
),

co2 as (
    select * from {{ ref('stg_co2_factors') }}
),

price as (
    select * from {{ ref('stg_price_day_ahead') }}
),

-- 1. Pivot : une colonne par source, et par famille
power_pivot as (
    select
        interval_start_utc,
        interval_start_local,
        sum(case when metric = 'solar' then value end)                                              as solar_mw,
        sum(case when metric in ('wind_onshore', 'wind_offshore') then value end)                   as wind_mw,
        sum(case when metric = 'fossil_gas' then value end)                                         as gas_mw,
        sum(case when metric = 'fossil_hard_coal' then value end)                                   as coal_mw,
        sum(case when metric in ('solar', 'wind_onshore', 'wind_offshore', 'biomass') then value end) as renewable_mw,
        sum(case when metric in ('fossil_gas', 'fossil_hard_coal') then value end)                  as fossil_mw,
        sum(case when metric in ('nuclear', 'waste', 'others') then value end)                      as other_mw,
        sum(case when metric = 'load' then value end)                                               as load_mw,
        sum(case when metric = 'renewable_share_of_load' then value end)                            as renewable_share_pct
    from power
    group by interval_start_utc, interval_start_local
),

-- 2. CO2 par quart d'heure
co2_intensity as (
    select
        p.interval_start_utc,
        sum(p.value * 0.25)                                   as generation_mwh,
        sum(p.value * 0.25 * c.emissions) / 1000              as co2_tonnes,
        sum(p.value * c.emissions) / nullif(sum(p.value), 0)  as co2_kg_per_mwh
    from power p
    inner join co2 c
        on p.metric = c.production
    group by p.interval_start_utc
),

-- 3. Prix + production : on garde les lignes des deux côtés
combined as (
    select
        coalesce(pr.interval_start_utc, pp.interval_start_utc)       as interval_start_utc,
        coalesce(pr.interval_start_local, pp.interval_start_local)   as interval_start_local,
        pr.price_eur_mwh,
        pp.solar_mw,
        pp.wind_mw,
        pp.gas_mw,
        pp.coal_mw,
        pp.renewable_mw,
        pp.fossil_mw,
        pp.other_mw,
        pp.load_mw,
        pp.renewable_share_pct
    from price pr
    full outer join power_pivot pp
        on pr.interval_start_utc = pp.interval_start_utc
)

select
    c.interval_start_utc,
    c.interval_start_local,
    c.interval_start_local::date        as date_local,
    hour(c.interval_start_local)        as hour_local,
    c.price_eur_mwh,
    c.solar_mw,
    c.wind_mw,
    c.gas_mw,
    c.coal_mw,
    c.renewable_mw,
    c.fossil_mw,
    c.other_mw,
    c.load_mw,
    c.renewable_share_pct,
    ci.co2_kg_per_mwh,
    ci.generation_mwh,
    ci.co2_tonnes
from combined c
left join co2_intensity ci
    on c.interval_start_utc = ci.interval_start_utc