-- BR-W14: Σ GMV / item của fact_seller_month theo tháng = Σ của fact_order_item (đơn bán) cùng tháng.
with a as (
    select month_date_key, sum(gmv) as gmv, sum(items_sold) as items
    from {{ ref('fact_seller_month') }}
    group by 1
),

b as (
    select (f.purchase_date_key / 100 * 100 + 1) as month_date_key, sum(f.item_price) as gmv, count(*) as items
    from {{ ref('fact_order_item') }} as f
    join {{ ref('dim_order_status') }} as st on st.order_status_key = f.order_status_key
    where st.counts_as_sale = 1 and f.purchase_date_key <> -1
    group by 1
)

select *
from a
full join b using (month_date_key)
where a.month_date_key is null or b.month_date_key is null
   or abs(a.gmv - b.gmv) > 0.01 or a.items <> b.items
