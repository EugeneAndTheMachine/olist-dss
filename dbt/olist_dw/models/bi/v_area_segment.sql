{#- P2: phân khúc của đúng run segment mà run p2_area_opportunity mới nhất đã dùng -#}
with latest_run as (
    select distinct o.segment_model_run_id as model_run_id
    from {{ source('ml_p2', 'area_opportunity') }} as o
    join (
        select model_run_id
        from {{ source('meta', 'model_registry') }}
        where model_name = 'p2_area_opportunity'
        order by trained_at desc
        limit 1
    ) as p on p.model_run_id = o.model_run_id
)

select
    s.geo_level,
    s.geo_code as state_code,
    s.segment,
    s.cluster_id,
    (s.features_json ->> 'orders_per_1000')::numeric as orders_per_1000,
    (s.features_json ->> 'gmv_12m')::numeric as gmv_12m,
    (s.features_json ->> 'yoy_growth')::numeric as yoy_growth,
    (s.features_json ->> 'aov')::numeric as aov,
    (s.features_json ->> 'local_share')::numeric as local_share,
    (s.features_json ->> 'customers_per_seller')::numeric as customers_per_seller,
    (s.features_json ->> 'late_rate')::numeric as late_rate,
    (s.features_json ->> 'avg_delivery_days')::numeric as avg_delivery_days,
    s.features_json,
    s.model_run_id,
    s.model_version
from {{ source('ml_p2', 'area_segment') }} as s
join latest_run as l on l.model_run_id = s.model_run_id
