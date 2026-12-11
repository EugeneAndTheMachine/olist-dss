{#- Power BI (trang Data Quality): lần chạy mới nhất của mỗi model, kèm cửa sổ train và chỉ số đánh giá. -#}
select distinct on (model_name)
    model_name,
    model_version,
    model_run_id,
    trained_at,
    train_window,
    metrics_json::text as metrics
from {{ source('meta', 'model_registry') }}
order by model_name, trained_at desc
