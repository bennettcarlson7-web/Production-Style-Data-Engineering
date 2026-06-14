with staging as (
    select snapshot_date, sum(market_cap) as market_cap
    from {{ ref('stg_crypto_market') }}
    group by 1
),
summary as (
    select snapshot_date, total_market_cap as market_cap
    from {{ ref('crypto_daily_summary') }}
)
select s.snapshot_date
from staging s
join summary m using (snapshot_date)
where abs(s.market_cap - m.market_cap) > 0.01
