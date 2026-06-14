#!/usr/bin/env bash
set -euo pipefail

echo "Starting PostgreSQL..."
docker compose up -d postgres

echo "Running Python ETL..."
docker compose run --rm etl

echo "Running dbt build..."
docker compose run --rm dbt build --profiles-dir .

echo "Running dbt source freshness..."
docker compose run --rm dbt source freshness --profiles-dir .

echo "Running database quality checks..."
docker compose run --rm etl python validation/run_quality_checks.py

echo "Querying analytics marts..."
docker compose exec -T postgres psql -U portfolio_user -d portfolio_warehouse < sql/03_analytics_queries.sql

echo "Done."
