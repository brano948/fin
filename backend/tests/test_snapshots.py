"""Tests for portfolio snapshot calculation and history."""

import pytest

from app.database import get_db
from app.market.cache import price_cache
from app.portfolio import take_snapshot


@pytest.fixture(autouse=True)
def seed_prices():
    price_cache.update("AAPL", 150.0)
    yield
    price_cache._prices.clear()


@pytest.mark.asyncio
async def test_take_snapshot_with_no_positions_equals_cash(db):
    conn = await get_db()
    try:
        await take_snapshot(conn)
        await conn.commit()
        cursor = await conn.execute("SELECT total_value FROM portfolio_snapshots")
        rows = await cursor.fetchall()
        assert [r[0] for r in rows] == [10000.0]
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_take_snapshot_values_positions_at_current_price(client):
    await client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    price_cache.update("AAPL", 160.0)

    conn = await get_db()
    try:
        await take_snapshot(conn)
        await conn.commit()
        cursor = await conn.execute(
            "SELECT total_value FROM portfolio_snapshots ORDER BY recorded_at DESC LIMIT 1"
        )
        row = await cursor.fetchone()
        # cash 8500 + 10 * 160
        assert row[0] == 10100.0
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_history_is_ordered_by_time(client):
    await client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "buy"})
    await client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "sell"})
    history = (await client.get("/api/portfolio/history")).json()
    assert len(history) >= 2
    times = [h["recorded_at"] for h in history]
    assert times == sorted(times)
