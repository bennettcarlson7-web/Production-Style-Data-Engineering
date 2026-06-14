"""Database-level quality checks for the portfolio project."""
from __future__ import annotations

import os
import sys

import psycopg

CHECKS = {
    "raw row count is positive": "select count(*) > 0 from raw.crypto_market_raw",
    "no negative prices": "select count(*) = 0 from analytics.stg_crypto_market where current_price < 0",
    "daily summary has rows": "select count(*) > 0 from marts.crypto_daily_summary",
    "daily summary equals staging market cap": """
        with s as (
            select snapshot_date, sum(market_cap) total from analytics.stg_crypto_market group by 1
        ), m as (
            select snapshot_date, total_market_cap total from marts.crypto_daily_summary
        )
        select count(*) = 0
        from s join m using (snapshot_date)
        where abs(s.total - m.total) > 0.01
    """,
}


def main() -> int:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("DATABASE_URL is required")
        return 2
    failures = []
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            for name, sql in CHECKS.items():
                cur.execute(sql)
                ok = cur.fetchone()[0]
                print(f"{name}: {'PASS' if ok else 'FAIL'}")
                if not ok:
                    failures.append(name)
    if failures:
        print("Quality checks failed:", failures)
        return 1
    print("All quality checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
