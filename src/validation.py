"""Lightweight data quality checks for CI and Airflow.
This mirrors common Great Expectations checks without requiring a running GX context.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Iterable

from src.etl import CryptoRecord


def validate_schema(records: Iterable[CryptoRecord]) -> list[str]:
    errors: list[str] = []
    seen = set()
    latest = None
    for r in records:
        key = (r.coin_id, r.extracted_at)
        if key in seen:
            errors.append(f"duplicate record: {key}")
        seen.add(key)
        if not r.coin_id or not r.symbol or not r.name:
            errors.append("required string fields cannot be empty")
        if r.current_price < 0 or r.market_cap < 0 or r.total_volume < 0:
            errors.append(f"negative numeric value for {r.coin_id}")
        if r.market_cap_rank <= 0:
            errors.append(f"invalid rank for {r.coin_id}")
        latest = max(latest, r.extracted_at) if latest else r.extracted_at
    if latest and latest < datetime.now(timezone.utc) - timedelta(hours=36):
        errors.append("freshness check failed: latest extracted_at is older than 36 hours")
    return errors


def summarize(records: Iterable[CryptoRecord]) -> dict[str, Decimal | int | str]:
    rows = list(records)
    if not rows:
        return {"row_count": 0, "total_market_cap": Decimal("0"), "top_coin": ""}
    top = sorted(rows, key=lambda r: r.market_cap, reverse=True)[0]
    return {"row_count": len(rows), "total_market_cap": sum((r.market_cap for r in rows), Decimal("0")), "top_coin": top.name}
