{#-
    fact_seller_month — periodic snapshot (grain: seller × tháng mua, sparse: chỉ tháng seller có bán).
    BR-W14: dựng từ fact_order_item (đơn bán, BR-K1) và cờ cấp đơn của fact_order_fulfillment, nên GMV / item khớp
    KPI chung. Phiên bản SCD2 của seller đổi đúng vào đầu tháng (BR-CW4-1), nên mọi item của seller trong một tháng
    có cùng seller_key: đó là tier seller có trong tháng.
    Đơn nhiều seller: đơn được đếm cho mỗi seller có item trong đơn (orders_sold không cộng được lên cấp sàn).
-#}
with sale_items as (
    select f.*
    from {{ ref('fact_order_item') }} as f
    join {{ ref('dim_order_status') }} as st on st.order_status_key = f.order_status_key
    where st.counts_as_sale = 1 and f.purchase_date_key <> -1
),

seller_order as (
    select
        i.seller_id,
        (i.purchase_date_key / 100 * 100 + 1) as month_date_key,
        i.order_id,
        max(i.seller_key) as seller_key,
        max(i.seller_geo_key) as seller_geo_key,
        count(*) as items,
        sum(i.item_price) as gmv,
        sum(i.freight_value) as freight
    from sale_items as i
    group by 1, 2, 3
)

select
    so.month_date_key,
    max(so.seller_key) as seller_key,
    max(so.seller_geo_key) as seller_geo_key,
    so.seller_id,
    count(*) as orders_sold,
    sum(so.items) as items_sold,
    sum(so.gmv) as gmv,
    sum(so.freight) as freight,
    sum(f.is_delivered) as delivered_orders,
    sum(f.is_late) as late_orders,
    sum(f.is_dispatch_late) as dispatch_late_orders,
    count(distinct so.seller_key) as _seller_versions
from seller_order as so
left join {{ ref('fact_order_fulfillment') }} as f on f.order_id = so.order_id
group by so.seller_id, so.month_date_key
