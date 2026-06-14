with source as (
    select * from {{ source('raw', 'crypto_market_raw') }}
),
cleaned as (
    select
        coin_id,
        lower(symbol) as symbol,
        initcap(name) as name,
        current_price,
        market_cap,
        total_volume,
        coalesce(price_change_percentage_24h, 0) as price_change_percentage_24h,
        market_cap_rank,
        extracted_at,
        cast(extracted_at as date) as snapshot_date,
        case
            when current_price >= 1000 then 'high_price'
            when current_price >= 10 then 'medium_price'
            else 'low_price'
        end as price_bucket,
        loaded_at
    from source
    where coin_id is not null
      and symbol is not null
      and current_price >= 0
      and market_cap >= 0
      and total_volume >= 0
)
select * from cleaned
