{#- Power BI (trang Data Quality): nhật ký từng bước pipeline (ingestion, dbt, ML, Airflow). -#}
select
    log_id,
    run_id,
    batch_id,
    step,
    status,
    started_at,
    ended_at,
    extract(epoch from ended_at - started_at)::numeric(12, 1) as duration_s,
    rows_in,
    rows_out,
    message
from {{ source('meta', 'etl_run_log') }}
