{#- P2: kết quả p2_area_opportunity mới nhất, 1 dòng / bang -#}
with latest_run as (
    select model_run_id
    from {{ source('meta', 'model_registry') }}
    where model_name = 'p2_area_opportunity'
    order by trained_at desc
    limit 1
)

select
    o.geo_level,
    o.geo_code as state_code,
    o.opportunity_score,
    o.rank,
    o.recommended_action,
    o.top_drivers,
    o.segment,
    o.gmv_12m,
    o.orders_12m,
    o.forecast_growth,
    o.supply_gap_share,
    o.late_rate,
    o.orders_per_1000,
    o.c_growth,
    o.c_size,
    o.c_supply_gap,
    o.c_ontime,
    o.low_volume_flag,
    o.forecast_model_run_id,
    o.segment_model_run_id,
    o.model_run_id,
    o.model_version
from {{ source('ml_p2', 'area_opportunity') }} as o
join latest_run as l on l.model_run_id = o.model_run_id
