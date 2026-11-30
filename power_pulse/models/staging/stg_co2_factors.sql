with sources as (
    select * from {{source('google_sheets_ref','c_02_factors')}}
) ,

renamed as (
    select 
        production_type as production,
        label_fr as label,
        GCO_2_EQ_PER_KWH as emissions,
        source

    from sources
)

select * from renamed