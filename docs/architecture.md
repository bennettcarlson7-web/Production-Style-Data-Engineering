# Production-Style Data Engineering Portfolio Project

## Architecture

```text
API/Data Source: CoinGecko
        ↓
Python ETL: extract, retry, clean, CSV audit, PostgreSQL load
        ↓
PostgreSQL: raw.crypto_market_raw
        ↓
dbt Transformations: analytics.stg_crypto_market
        ↓
Analytics Marts: marts.crypto_daily_summary, marts.crypto_market_leaders, marts.crypto_price_bucket_summary
        ↓
Airflow DAG: daily orchestration
        ↓
Data Quality: dbt tests, freshness checks, custom validation script
```

## Why this looks production-style

- Idempotent raw load with a natural primary key.
- Retry and timeout handling for the external API.
- Separate raw, staging, and mart layers.
- dbt lineage and tests.
- Airflow orchestration.
- CI checks for unit tests, linting, and Docker Compose validity.
- CSV output for replay/debugging.

## Analytics tables

### marts.crypto_daily_summary
Daily market-level KPIs.

### marts.crypto_market_leaders
Top 10 cryptocurrencies per day by market capitalization.

### marts.crypto_price_bucket_summary
Market summary grouped by price bucket.
