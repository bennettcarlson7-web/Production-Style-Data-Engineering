-- Example BI queries after dbt build
select * from marts.crypto_daily_summary order by snapshot_date desc;
select * from marts.crypto_market_leaders order by market_cap desc limit 10;
select * from marts.crypto_price_bucket_summary order by total_market_cap desc;
