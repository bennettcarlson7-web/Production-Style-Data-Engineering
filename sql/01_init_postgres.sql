create schema if not exists raw;
create schema if not exists analytics;
create schema if not exists marts;

create table if not exists raw.crypto_market_raw (
    coin_id text not null,
    symbol text not null,
    name text not null,
    current_price numeric(20, 8) not null,
    market_cap numeric(30, 2) not null,
    total_volume numeric(30, 2) not null,
    price_change_percentage_24h numeric(12, 6),
    market_cap_rank int not null,
    extracted_at timestamptz not null,
    loaded_at timestamptz not null default now(),
    primary key (coin_id, extracted_at)
);

create index if not exists idx_crypto_market_raw_extracted_at on raw.crypto_market_raw(extracted_at);
create index if not exists idx_crypto_market_raw_rank on raw.crypto_market_raw(market_cap_rank);
