"""Airflow DAG for the production-style crypto DE portfolio project."""
from __future__ import annotations

import os
from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.operators.bash import BashOperator

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


@dag(
    dag_id="crypto_de_portfolio_pipeline",
    description="Extract crypto market data, load Postgres, run dbt, validate quality, and publish marts.",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    default_args=DEFAULT_ARGS,
    tags=["portfolio", "etl", "dbt", "data-quality"],
)
def crypto_de_portfolio_pipeline():
    @task
    def extract_load() -> dict:
        from src.etl import run_etl

        return run_etl(
            database_url=os.environ["DATABASE_URL"],
            output_dir=os.environ.get("OUTPUT_DIR", "/opt/airflow/data"),
        )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command="cd /opt/airflow/dbt && dbt build --profiles-dir .",
    )

    dbt_freshness = BashOperator(
        task_id="dbt_source_freshness",
        bash_command="cd /opt/airflow/dbt && dbt source freshness --profiles-dir .",
    )

    @task
    def print_summary(etl_result: dict) -> None:
        print("ETL result:", etl_result)
        print("Analytics tables created by dbt:")
        print("- marts.crypto_daily_summary")
        print("- marts.crypto_market_leaders")
        print("- marts.crypto_price_bucket_summary")

    result = extract_load()
    result >> dbt_build >> dbt_freshness >> print_summary(result)


crypto_de_portfolio_pipeline()
