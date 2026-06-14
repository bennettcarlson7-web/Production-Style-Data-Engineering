# Production-Style Data Engineering Portfolio Project

This project demonstrates a complete data engineering pipeline with ingestion, orchestration, warehouse storage, transformations, validation, and analytics marts.

## Architecture

```text
CoinGecko API
    ↓
Python ETL
    ↓
PostgreSQL raw layer
    ↓
dbt staging and marts
    ↓
Airflow DAG orchestration
    ↓
Data quality checks
    ↓
Analytics tables
```

## Project structure

```text
de_portfolio_project/
├── src/
│   ├── etl.py
│   └── validation.py
├── sql/
│   ├── 01_init_postgres.sql
│   ├── 02_sample_data.sql
│   └── 03_analytics_queries.sql
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── models/
│   │   ├── sources.yml
│   │   ├── staging/stg_crypto_market.sql
│   │   └── marts/
│   │       ├── crypto_daily_summary.sql
│   │       ├── crypto_market_leaders.sql
│   │       └── crypto_price_bucket_summary.sql
│   ├── macros/test_non_negative_number.sql
│   └── tests/assert_daily_summary_matches_staging.sql
├── dags/
│   └── crypto_portfolio_dag.py
├── validation/
│   └── run_quality_checks.py
├── tests/
│   └── test_etl.py
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── run_project.sh
├── requirements.txt
└── requirements-lite.txt
```

## What it builds

### Raw table

```text
raw.crypto_market_raw
```

### dbt staging model

```text
analytics.stg_crypto_market
```

### Analytics marts

```text
marts.crypto_daily_summary
marts.crypto_market_leaders
marts.crypto_price_bucket_summary
```

## Run end-to-end with Docker

```bash
chmod +x run_project.sh
./run_project.sh
```

This command will:

1. Start PostgreSQL.
2. Run the Python ETL container.
3. Save extracted API data as CSV under `data/`.
4. Load cleaned records into `raw.crypto_market_raw`.
5. Run `dbt build`.
6. Run dbt source freshness checks.
7. Run custom database quality checks.
8. Print mart query results.

## Run individual steps

Start PostgreSQL:

```bash
docker compose up -d postgres
```

Run Python ETL:

```bash
docker compose run --rm etl
```

Run dbt:

```bash
docker compose run --rm dbt build --profiles-dir .
```

Run freshness checks:

```bash
docker compose run --rm dbt source freshness --profiles-dir .
```

Run quality checks:

```bash
docker compose run --rm etl python validation/run_quality_checks.py
```

Query analytics marts:

```bash
docker compose exec -T postgres psql -U portfolio_user -d portfolio_warehouse < sql/03_analytics_queries.sql
```

## Run Airflow

Initialize Airflow:

```bash
docker compose up airflow-init
```

Start the Airflow webserver and scheduler:

```bash
docker compose up -d airflow-webserver airflow-scheduler
```

Open:

```text
http://localhost:8080
```

Login:

```text
Username: airflow
Password: airflow
```

Trigger the DAG:

```bash
docker compose exec airflow-scheduler airflow dags trigger crypto_de_portfolio_pipeline
```

## Run local tests without Docker

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-lite.txt
pytest -q
ruff check src tests validation
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-lite.txt
pytest -q
ruff check src tests validation
```

## dbt lineage

Generate docs:

```bash
docker compose run --rm dbt docs generate --profiles-dir .
```

Serve docs:

```bash
docker compose run --rm --service-ports dbt docs serve --profiles-dir . --host 0.0.0.0
```

Then open the displayed local URL and view the lineage graph:

```text
source raw.crypto_market_raw
        ↓
stg_crypto_market
        ↓
crypto_daily_summary
crypto_market_leaders
crypto_price_bucket_summary
```

## Portfolio talking points

This project demonstrates:

- API ingestion with retries and logging.
- Data cleaning and invalid record handling.
- PostgreSQL warehouse design with raw, analytics, and marts schemas.
- dbt transformations, tests, source freshness, and lineage.
- Airflow orchestration.
- Data quality validation.
- Dockerized local development.
- CI pipeline with linting and tests.
