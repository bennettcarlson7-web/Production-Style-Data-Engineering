with ranked as (
    select
        *,
        row_number() over (partition by snapshot_date order by market_cap desc) as market_cap_position
    from {{ ref('stg_crypto_market') }}
)
select
    snapshot_date,
    market_cap_position,
    coin_id,
    symbol,
    name,
    current_price,
    market_cap,
    total_volume,
    price_change_percentage_24h
from ranked
where market_cap_position <= 10
