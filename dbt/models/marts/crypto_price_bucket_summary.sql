select
    snapshot_date,
    price_bucket,
    count(*) as coin_count,
    sum(market_cap) as total_market_cap,
    avg(current_price) as avg_price,
    avg(price_change_percentage_24h) as avg_24h_change_pct
from {{ ref('stg_crypto_market') }}
group by 1, 2
