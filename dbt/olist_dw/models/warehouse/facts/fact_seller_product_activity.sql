{#-
    fact_seller_product_activity — factless fact (grain: seller × sản phẩm × tháng mua).
    BR-W14: ghi nhận "seller đã bán sản phẩm này trong tháng" (đơn bán, BR-K1), không có measure. Trả lời các câu hỏi
    về độ phủ: bao nhiêu seller bán một category, bao nhiêu sản phẩm một seller bán; đếm bằng COUNT / DISTINCT.
-#}
select distinct
    (f.purchase_date_key / 100 * 100 + 1) as month_date_key,
    f.seller_key,
    f.product_key,
    f.seller_id
from {{ ref('fact_order_item') }} as f
join {{ ref('dim_order_status') }} as st on st.order_status_key = f.order_status_key
where st.counts_as_sale = 1 and f.purchase_date_key <> -1
