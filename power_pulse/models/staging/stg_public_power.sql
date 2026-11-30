with sources as (
    select * from {{source('energy_charts','public_power')}}
),

renamed as (
    select 
        area as country,
        convert_timezone('UTC',"TIMESTAMP"::timestamp_tz )::timestamp_ntz as interval_start_utc,
        convert_timezone('Europe/Amsterdam',"TIMESTAMP"::timestamp_tz)::timestamp_ntz as interval_start_local,
        series as metric,
        value
    from sources 
)

select * from renamed 

