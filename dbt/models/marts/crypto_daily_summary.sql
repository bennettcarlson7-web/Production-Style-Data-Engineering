select
    snapshot_date,
    count(*) as coin_count,
    sum(market_cap) as total_market_cap,
    avg(current_price) as avg_current_price,
    sum(total_volume) as total_volume,
    max(extracted_at) as latest_snapshot_at
from {{ ref('stg_crypto_market') }}
group by 1
