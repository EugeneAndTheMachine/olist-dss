{#-
    BR-CW4-1: seller × tháng, từ tháng bán đầu tiên của seller tới tháng của analysis_end (tháng không bán = 0).
    Đọc từ staging (không từ fact: fact_order_item cần dim_seller, tránh vòng phụ thuộc), cùng rule với KPI:
    đơn bán = order_status_map.counts_as_sale (BR-K1), GMV = Σ price theo tháng mua (BR-CW8-2).
    Tier (seed seller_tier_rules) chỉ theo GMV 3 tháng gần nhất: ngưỡng cao nhất mà seller đạt.
-#}
with gmv_month as (
    select
        i.seller_id,
        date_trunc('month', o.purchased_at)::date as month_date,
        sum(i.price) as gmv
    from {{ ref('stg_order_items') }} as i
    join {{ ref('stg_orders') }} as o on o.order_id = i.order_id
    join {{ ref('order_status_map') }} as s on s.order_status = o.order_status
    where s.counts_as_sale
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

rolling as (
    select
        g.seller_id,
        g.month_date,
        coalesce(gm.gmv, 0) as gmv,
        sum(coalesce(gm.gmv, 0)) over (
            partition by g.seller_id order by g.month_date rows between 2 preceding and current row
        ) as gmv_3m
    from grid as g
    left join gmv_month as gm on gm.seller_id = g.seller_id and gm.month_date = g.month_date
),

rules as (
    select * from {{ ref('seller_tier_rules') }}
)

select
    r.seller_id,
    r.month_date,
    r.gmv,
    r.gmv_3m,
    t.tier as seller_tier,
    t.rule_version as tier_rule_version
from rolling as r
join lateral (
    select tier, rule_version
    from rules
    where (r.gmv_3m = 0 and min_gmv_3m = 0) or (r.gmv_3m > 0 and min_gmv_3m > 0 and r.gmv_3m >= min_gmv_3m)
    order by tier_order
    limit 1
) as t on true
