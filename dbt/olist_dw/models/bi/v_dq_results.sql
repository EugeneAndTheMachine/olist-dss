{#- Power BI (trang Data Quality): kết quả test dbt do ingestion/meta_publish.py ghi; cờ lần chạy mới nhất. -#}
with latest as (
    select run_id
    from {{ source('meta', 'dq_results') }}
    order by executed_at desc
    limit 1
)

select
    d.run_id,
    d.test_name,
    d.test_type,
    d.model,
    d.status,
    d.failures,
    d.executed_at,
    (d.run_id = l.run_id)::int::smallint as is_latest_run
from {{ source('meta', 'dq_results') }} as d
cross join latest as l
