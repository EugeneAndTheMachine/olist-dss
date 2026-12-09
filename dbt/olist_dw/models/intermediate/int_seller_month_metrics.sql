{#-
    BR-CW4-1: seller × tháng, từ tháng bán đầu tiên của seller tới tháng của analysis_end (tháng không bán = 0).
    Đọc từ staging (không từ fact: fact_order_item cần dim_seller, tránh vòng phụ thuộc), cùng rule với KPI:
    đơn bán = order_status_map.counts_as_sale (BR-K1), GMV = Σ price (BR-CW8-2), trễ = stg_orders.is_late (BR-O3).
    - GMV theo tháng mua.
    - delivered / late theo tháng KHÁCH NHẬN HÀNG: tier xét cuối tháng M chỉ dùng kết quả giao đã biết tới cuối M.
    Đơn nhiều seller: mỗi seller có item trong đơn đều được tính đơn đó (đánh giá seller, không cộng lên cấp sàn).
    Tier (seed seller_tier_rules): theo GMV 3 tháng; hạ 1 bậc khi late rate 3 tháng ≥ ngưỡng và đủ số đơn giao.
-#}
with sale_items as (
    select
        i.seller_id,
        i.order_id,
        i.price,
        o.purchased_at,
        o.delivered_customer_at,
        o.is_delivered,
        o.is_late
    from {{ ref('stg_order_items') }} as i
    join {{ ref('stg_orders') }} as o on o.order_id = i.order_id
    join {{ ref('order_status_map') }} as s on s.order_status = o.order_status
    where s.counts_as_sale
),

gmv_month as (
    select seller_id, date_trunc('month', purchased_at)::date as month_date, sum(price) as gmv
    from sale_items
    group by 1, 2
),

delivery_month as (
    select
        seller_id,
        date_trunc('month', delivered_customer_at)::date as month_date,
        count(distinct order_id) as delivered_orders,
        count(distinct case when is_late then order_id end) as late_orders
    from sale_items
    where is_delivered and delivered_customer_at is not null
    group by 1, 2
),

first_month as (
    select seller_id, min(month_date) as first_month
    from gmv_month
    group by 1
),

grid as (
    select f.seller_id, m.month_date::date as month_date
    from first_month as f
    cross join lateral generate_series(
        f.first_month, date_trunc('month', '{{ var("analysis_end") }}'::date), interval '1 month'
    ) as m (month_date)
),

monthly as (
    select
        g.seller_id,
        g.month_date,
        coalesce(gm.gmv, 0) as gmv,
        coalesce(dm.delivered_orders, 0) as delivered_orders,
        coalesce(dm.late_orders, 0) as late_orders
    from grid as g
    left join gmv_month as gm on gm.seller_id = g.seller_id and gm.month_date = g.month_date
    left join delivery_month as dm on dm.seller_id = g.seller_id and dm.month_date = g.month_date
),

rolling as (
    select
        *,
        sum(gmv) over w as gmv_3m,
        sum(delivered_orders) over w as delivered_3m,
        sum(late_orders) over w as late_3m
    from monthly
    window w as (partition by seller_id order by month_date rows between 2 preceding and current row)
),

rules as (
    select * from {{ ref('seller_tier_rules') }}
),

base_tier as (
    select
        r.*,
        (
            select t.tier_order
            from rules as t
            where (r.gmv_3m = 0 and t.min_gmv_3m = 0) or (r.gmv_3m > 0 and t.min_gmv_3m > 0 and r.gmv_3m >= t.min_gmv_3m)
            order by t.tier_order
            limit 1
        ) as base_tier_order
    from rolling as r
),

scored as (
    select
        b.*,
        b.late_3m::numeric / nullif(b.delivered_3m, 0) as late_rate_3m,
        (
            b.delivered_3m >= p.demote_min_delivered
            and b.late_3m::numeric / b.delivered_3m >= p.demote_late_rate
            and b.base_tier_order in (1, 2)
        ) as is_demoted,
        p.rule_version
    from base_tier as b
    cross join (select distinct rule_version, demote_late_rate, demote_min_delivered from rules) as p
)

select
    s.seller_id,
    s.month_date,
    s.gmv,
    s.delivered_orders,
    s.late_orders,
    s.gmv_3m,
    s.delivered_3m,
    s.late_3m,
    s.late_rate_3m,
    t.tier as seller_tier,
    s.is_demoted::int::smallint as is_demoted,
    s.rule_version as tier_rule_version
from scored as s
join rules as t on t.tier_order = s.base_tier_order + case when s.is_demoted then 1 else 0 end
