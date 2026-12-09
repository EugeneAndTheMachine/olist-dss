{#- P2: dự báo của đúng run forecast mà run p2_area_opportunity mới nhất đã dùng (trang 5 không ghép hai lần chạy) -#}
with latest_run as (
    select distinct o.forecast_model_run_id as model_run_id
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
    f.month,
    to_char(f.month, 'YYYYMMDD')::int as month_date_key,
    f.geo_level,
    f.geo_code,
    case when f.geo_level = 'state' then f.geo_code end as state_code,
    case when f.geo_level = 'region' then f.geo_code end as region_name,
    f.metric,
    f.yhat,
    f.yhat_lower,
    f.yhat_upper,
    f.actual,
    f.is_backtest,
    f.is_sparse,
    f.model_name,
    f.model_version,
    f.model_run_id
from {{ source('ml_p2', 'area_forecast') }} as f
join latest_run as l on l.model_run_id = f.model_run_id
