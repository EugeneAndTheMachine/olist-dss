{#-
    C-W4: dim_seller — SCD Type 2 trên seller_tier (BR-W10), Type 1 trên các cột còn lại. 1 dòng / phiên bản seller.
    Quy ước (BR-CW4-0, khớp BR-CW8-1 / BR-CW10-1): khoảng đóng [valid_from, valid_to]; phiên bản đầu từ 1900-01-01,
    phiên bản hiện hành tới 9999-12-31; fact tra bằng ngày mua: purchase::date between valid_from and valid_to.

    BR-CW4-1: tier xét cuối tháng M (int_seller_month_metrics, seed seller_tier_rules) có hiệu lực từ ngày đầu tháng
    M+1, nên đơn mua trong một tháng chỉ thấy tier tính từ dữ liệu trước tháng đó. Các tháng liền nhau cùng tier gộp
    thành 1 phiên bản. Phiên bản đầu 'Not scored' (1900-01-01 → trước tier đầu tiên) giữ seller_key như bước 1;
    seller chưa từng bán chỉ có phiên bản này.
-#}
with tier_effective as (
    select
        seller_id,
        (month_date + interval '1 month')::date as effective_from,
        seller_tier,
        tier_rule_version
    from {{ ref('int_seller_month_metrics') }}
),

changes as (
    select
        *,
        lag(seller_tier) over (partition by seller_id order by effective_from) as prev_tier
    from tier_effective
),

scored_versions as (
    select seller_id, seller_tier, tier_rule_version, effective_from as valid_from
    from changes
    where prev_tier is null or prev_tier <> seller_tier
),

all_versions as (
    select
        s.seller_id,
        'Not scored'::text as seller_tier,
        null::text as tier_rule_version,
        '1900-01-01'::date as valid_from
    from {{ ref('stg_sellers') }} as s

    union all

    select seller_id, seller_tier, tier_rule_version, valid_from
    from scored_versions
),

versions as (
    select
        v.seller_id,
        s.seller_zip_prefix,
        row_number() over (partition by v.seller_id order by v.valid_from)::int as version_no,
        v.seller_tier,
        v.tier_rule_version,
        v.valid_from,
        coalesce(
            (lead(v.valid_from) over (partition by v.seller_id order by v.valid_from) - 1),
            '9999-12-31'::date
        ) as valid_to
    from all_versions as v
    join {{ ref('stg_sellers') }} as s on s.seller_id = v.seller_id
)

select
    {{ int_sk(['v.seller_id', 'v.valid_from']) }} as seller_key,
    v.seller_id,
    v.version_no,
    {{ coalesce_key('g.geo_key') }} as seller_geo_key,
    v.seller_tier,
    v.tier_rule_version,
    v.valid_from,
    v.valid_to,
    (v.valid_to = '9999-12-31'::date)::int::smallint as is_current
from versions as v
left join {{ ref('dim_geography') }} as g on g.zip_prefix = v.seller_zip_prefix

union all

select
    {{ unknown_key() }}, 'unknown', 1, {{ unknown_key() }}, 'Unknown', null,
    '1900-01-01'::date, '9999-12-31'::date, 1::smallint
