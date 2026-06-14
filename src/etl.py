"""Production-style crypto market ETL.

Extracts data from CoinGecko, cleans records, saves an audit CSV, and loads into
PostgreSQL raw/staging tables. The functions are intentionally testable so the
same business logic can be used by Airflow, CLI, and CI tests.
"""
from __future__ import annotations

import argparse
import csv
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable

import requests

try:
    import psycopg
except Exception:  # pragma: no cover - psycopg may not be installed in unit-test-only env
    psycopg = None

LOGGER = logging.getLogger("crypto_etl")
API_URL = "https://api.coingecko.com/api/v3/coins/markets"
DEFAULT_PARAMS = {
    "vs_currency": "usd",
    "order": "market_cap_desc",
    "per_page": 10,
    "page": 1,
    "sparkline": "false",
}
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class CryptoRecord:
    coin_id: str
    symbol: str
    name: str
    current_price: Decimal
    market_cap: Decimal
    total_volume: Decimal
    price_change_percentage_24h: Decimal
    market_cap_rank: int
    extracted_at: datetime

    @property
    def price_bucket(self) -> str:
        if self.current_price >= Decimal("1000"):
            return "high_price"
        if self.current_price >= Decimal("10"):
            return "medium_price"
        return "low_price"


def fetch_market_data(url: str = API_URL, params: dict[str, Any] | None = None, retries: int = 3, timeout: int = 15) -> list[dict[str, Any]]:
    params = params or DEFAULT_PARAMS
    last_error: Exception | None = None

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, params=params, timeout=timeout)
            if response.status_code in RETRYABLE_STATUS_CODES:
                raise requests.HTTPError(f"Retryable HTTP status {response.status_code}", response=response)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise ValueError("CoinGecko response must be a list")
            LOGGER.info("Fetched %s crypto records", len(payload))
            return payload
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            LOGGER.warning("Fetch attempt %s/%s failed: %s", attempt, retries, exc)
            if attempt < retries:
                time.sleep(2 ** (attempt - 1))

    raise RuntimeError(f"Failed to fetch market data after {retries} attempts") from last_error


def _decimal(value: Any, field: str) -> Decimal:
    if value is None or value == "":
        raise ValueError(f"{field} is missing")
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field} is not numeric: {value}") from exc
    if parsed < 0 and field in {"current_price", "market_cap", "total_volume"}:
        raise ValueError(f"{field} cannot be negative")
    return parsed


def clean_records(raw_records: Iterable[dict[str, Any]], extracted_at: datetime | None = None) -> tuple[list[CryptoRecord], list[dict[str, Any]]]:
    extracted_at = extracted_at or datetime.now(timezone.utc)
    valid: list[CryptoRecord] = []
    rejected: list[dict[str, Any]] = []

    for row in raw_records:
        try:
            coin_id = str(row.get("id") or "").strip()
            symbol = str(row.get("symbol") or "").strip().lower()
            name = str(row.get("name") or "").strip()
            if not coin_id or not symbol or not name:
                raise ValueError("id, symbol, and name are required")
            rank = int(row.get("market_cap_rank") or 0)
            if rank <= 0:
                raise ValueError("market_cap_rank must be positive")

            valid.append(
                CryptoRecord(
                    coin_id=coin_id,
                    symbol=symbol,
                    name=name,
                    current_price=_decimal(row.get("current_price"), "current_price"),
                    market_cap=_decimal(row.get("market_cap"), "market_cap"),
                    total_volume=_decimal(row.get("total_volume"), "total_volume"),
                    price_change_percentage_24h=_decimal(row.get("price_change_percentage_24h") or 0, "price_change_percentage_24h"),
                    market_cap_rank=rank,
                    extracted_at=extracted_at,
                )
            )
        except Exception as exc:  # noqa: BLE001
            rejected.append({"row": row, "reason": str(exc)})

    LOGGER.info("Cleaned records: valid=%s rejected=%s", len(valid), len(rejected))
    return valid, rejected


def save_csv(records: list[CryptoRecord], output_dir: str | Path = "data") -> Path:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    filename = f"crypto_market_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.csv"
    path = Path(output_dir) / filename
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(CryptoRecord.__dataclass_fields__.keys()) + ["price_bucket"])
        writer.writeheader()
        for r in records:
            row = r.__dict__.copy()
            row["extracted_at"] = r.extracted_at.isoformat()
            row["price_bucket"] = r.price_bucket
            writer.writerow(row)
    LOGGER.info("Saved CSV: %s", path)
    return path


def load_postgres(records: list[CryptoRecord], database_url: str) -> int:
    if psycopg is None:
        raise RuntimeError("psycopg is not installed. Install requirements.txt first.")
    if not records:
        return 0

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                insert into raw.crypto_market_raw (
                    coin_id, symbol, name, current_price, market_cap, total_volume,
                    price_change_percentage_24h, market_cap_rank, extracted_at
                ) values (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                on conflict (coin_id, extracted_at) do update set
                    symbol = excluded.symbol,
                    name = excluded.name,
                    current_price = excluded.current_price,
                    market_cap = excluded.market_cap,
                    total_volume = excluded.total_volume,
                    price_change_percentage_24h = excluded.price_change_percentage_24h,
                    market_cap_rank = excluded.market_cap_rank
                """,
                [
                    (
                        r.coin_id, r.symbol, r.name, r.current_price, r.market_cap,
                        r.total_volume, r.price_change_percentage_24h, r.market_cap_rank,
                        r.extracted_at,
                    )
                    for r in records
                ],
            )
    return len(records)


def run_etl(database_url: str | None = None, output_dir: str | Path = "data") -> dict[str, Any]:
    raw = fetch_market_data()
    cleaned, rejected = clean_records(raw)
    csv_path = save_csv(cleaned, output_dir)
    loaded = load_postgres(cleaned, database_url) if database_url else 0
    return {"fetched": len(raw), "valid": len(cleaned), "rejected": len(rejected), "loaded": loaded, "csv_path": str(csv_path)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    parser.add_argument("--output-dir", default=os.getenv("OUTPUT_DIR", "data"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    result = run_etl(args.database_url, args.output_dir)
    LOGGER.info("ETL result: %s", result)
    print(result)


if __name__ == "__main__":
    main()
