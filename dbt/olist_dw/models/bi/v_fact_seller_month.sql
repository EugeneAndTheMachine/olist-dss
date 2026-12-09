{#- Power BI: fact_seller_month (seller × tháng) trong cửa sổ phân tích; nối v_dim_seller, v_dim_seller_geo, v_dim_date. -#}
select
    month_date_key,
    seller_key,
    seller_geo_key,
    seller_id,
    orders_sold,
    items_sold,
    gmv,
    freight,
    delivered_orders,
    late_orders,
    dispatch_late_orders
from {{ ref('fact_seller_month') }}
where month_date_key between {{ var('analysis_start') | replace('-', '') }} and {{ var('analysis_end') | replace('-', '') }}
