-- Output ML của P2 (ML-2a forecast, ML-2b segment, ML-2c opportunity). Append-only theo model_run_id;
-- view bi lấy run mới nhất. Idempotent: make db-init áp lại được trên DB đang có.
create table if not exists ml.area_forecast (
    month          date not null,
    geo_level      text not null check (geo_level in ('state', 'region')),
    geo_code       text not null,
    metric         text not null check (metric in ('gmv', 'orders')),
    yhat           numeric,
    yhat_lower     numeric,
    yhat_upper     numeric,
    model_name     text not null,
    is_backtest    smallint not null,
    is_sparse      smallint not null,
    actual         numeric,
    model_run_id   uuid not null,
    model_version  text not null
);

create table if not exists ml.area_segment (
    geo_level      text not null check (geo_level in ('state')),
    geo_code       text not null,
    segment        text not null,
    cluster_id     int not null,
    features_json  jsonb not null,
    model_run_id   uuid not null,
    model_version  text not null
);

create table if not exists ml.area_opportunity (
    geo_level              text not null check (geo_level in ('state')),
    geo_code               text not null,
    opportunity_score      numeric,
    rank                   int,
    recommended_action     text,
    top_drivers            text,
    segment                text,
    gmv_12m                numeric,
    orders_12m             numeric,
    forecast_growth        numeric,
    supply_gap_share       numeric,
    late_rate              numeric,
    orders_per_1000        numeric,
    c_growth               numeric,
    c_size                 numeric,
    c_supply_gap           numeric,
    c_ontime               numeric,
    low_volume_flag        smallint not null,
    forecast_model_run_id  uuid,
    segment_model_run_id   uuid,
    model_run_id           uuid not null,
    model_version          text not null
);

create index if not exists area_forecast_run_idx on ml.area_forecast (model_run_id);
create index if not exists area_segment_run_idx on ml.area_segment (model_run_id);
create index if not exists area_opportunity_run_idx on ml.area_opportunity (model_run_id);
