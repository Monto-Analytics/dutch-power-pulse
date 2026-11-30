with source as (
    select * from {{source('energy_charts','price_day_ahead')}}

),

renamed as (
    select 
        area as bidding_zone,
        convert_timezone('UTC',"TIMESTAMP"::timestamp_tz)::timestamp_ntz as interval_start_utc,
        convert_timezone('Europe/Amsterdam', "TIMESTAMP"::timestamp_tz)::timestamp_ntz as interval_start_local,
        value as price_eur_mwh
    from source
    where series ='day_ahead_price'
)

select * from renamed 