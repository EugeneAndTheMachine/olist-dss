{#- Power BI: factless fact seller × sản phẩm × tháng trong cửa sổ phân tích. -#}
select month_date_key, seller_key, product_key, seller_id
from {{ ref('fact_seller_product_activity') }}
where month_date_key between {{ var('analysis_start') | replace('-', '') }} and {{ var('analysis_end') | replace('-', '') }}
