from datetime import datetime, timezone, timedelta
from decimal import Decimal

from src.etl import clean_records, CryptoRecord
from src.validation import validate_schema, summarize


def test_clean_records_accepts_valid_rows():
    raw = [{
        "id": "bitcoin", "symbol": "btc", "name": "Bitcoin",
        "current_price": 65000, "market_cap": 1000000,
        "total_volume": 50000, "price_change_percentage_24h": 1.2,
        "market_cap_rank": 1,
    }]
    valid, rejected = clean_records(raw, datetime(2026, 6, 14, tzinfo=timezone.utc))
    assert len(valid) == 1
    assert not rejected
    assert valid[0].price_bucket == "high_price"


def test_clean_records_rejects_missing_name():
    valid, rejected = clean_records([{"id": "x", "symbol": "x", "current_price": 1, "market_cap": 1, "total_volume": 1, "market_cap_rank": 1}])
    assert valid == []
    assert len(rejected) == 1


def test_quality_check_detects_duplicates():
    now = datetime.now(timezone.utc)
    r = CryptoRecord("bitcoin", "btc", "Bitcoin", Decimal("1"), Decimal("2"), Decimal("3"), Decimal("0"), 1, now)
    errors = validate_schema([r, r])
    assert any("duplicate" in e for e in errors)


def test_summary_returns_top_coin():
    now = datetime.now(timezone.utc)
    rows = [
        CryptoRecord("a", "a", "A", Decimal("1"), Decimal("5"), Decimal("1"), Decimal("0"), 1, now),
        CryptoRecord("b", "b", "B", Decimal("1"), Decimal("10"), Decimal("1"), Decimal("0"), 2, now),
    ]
    s = summarize(rows)
    assert s["row_count"] == 2
    assert s["top_coin"] == "B"
    assert s["total_market_cap"] == Decimal("15")
