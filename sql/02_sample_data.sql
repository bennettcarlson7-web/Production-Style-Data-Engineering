insert into raw.crypto_market_raw (
    coin_id, symbol, name, current_price, market_cap, total_volume,
    price_change_percentage_24h, market_cap_rank, extracted_at
) values
('bitcoin','btc','Bitcoin',65000.00,1280000000000,35000000000,1.25,1, now()),
('ethereum','eth','Ethereum',3200.00,384000000000,19000000000,-0.40,2, now()),
('solana','sol','Solana',150.00,70000000000,4500000000,3.10,5, now())
on conflict (coin_id, extracted_at) do nothing;
