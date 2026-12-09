-- BR-CW4-0 / BR-CW4-1: mọi item có seller_id nằm trong dim_seller phải tra ra một phiên bản thật (không rơi về -1)
-- và phiên bản đó hiệu lực tại ngày mua. Khoảng liền nhau đã được assert_dim_seller_scd2_valid kiểm.
select f.order_id, f.order_item_id, f.seller_id, f.seller_key, d.valid_from, d.valid_to, f.purchase_date_key
from {{ ref('fact_order_item') }} as f
left join {{ ref('dim_seller') }} as d on d.seller_key = f.seller_key
where f.seller_id in (select seller_id from {{ ref('dim_seller') }} where seller_key <> -1)
  and (
      f.seller_key = -1
      or d.seller_id <> f.seller_id
      or (f.purchase_date_key <> -1
          and to_date(f.purchase_date_key::text, 'YYYYMMDD') not between d.valid_from and d.valid_to)
  )
