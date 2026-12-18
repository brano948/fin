"""Tests for watchlist endpoints."""

import pytest

from app.database import DEFAULT_TICKERS
from app.market.cache import price_cache


@pytest.fixture(autouse=True)
def seed_prices():
    price_cache.update("AAPL", 190.0)
    price_cache.update("AAPL", 191.0)
    yield
    price_cache._prices.clear()


@pytest.mark.asyncio
async def test_get_watchlist_returns_seeded_defaults(client):
    resp = await client.get("/api/watchlist")
    assert resp.status_code == 200
    items = resp.json()
    assert sorted(i["ticker"] for i in items) == sorted(DEFAULT_TICKERS)
    assert len(items) == 10


@pytest.mark.asyncio
async def test_get_watchlist_includes_latest_price_and_change(client):
    items = {i["ticker"]: i for i in (await client.get("/api/watchlist")).json()}
    aapl = items["AAPL"]
    assert aapl["price"] == 191.0
    assert aapl["previous_price"] == 190.0
    assert aapl["change_percent"] == round((191.0 - 190.0) / 190.0 * 100, 2)
    # Ticker without a price yet
    assert items["GOOGL"]["price"] is None


@pytest.mark.asyncio
async def test_add_ticker_normalises_case_and_whitespace(client):
    resp = await client.post("/api/watchlist", json={"ticker": "  pypl "})
    assert resp.status_code == 200
    assert resp.json()["ticker"] == "PYPL"

    tickers = [i["ticker"] for i in (await client.get("/api/watchlist")).json()]
    assert "PYPL" in tickers
    assert len(tickers) == 11


@pytest.mark.asyncio
async def test_add_duplicate_ticker_returns_409(client):
    resp = await client.post("/api/watchlist", json={"ticker": "aapl"})
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_add_empty_ticker_returns_400(client):
    resp = await client.post("/api/watchlist", json={"ticker": "   "})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_add_new_ticker_without_price_returns_null_price(client):
    resp = await client.post("/api/watchlist", json={"ticker": "ZZZZ"})
    assert resp.status_code == 200
    assert resp.json()["price"] is None


@pytest.mark.asyncio
async def test_delete_ticker_removes_it(client):
    resp = await client.delete("/api/watchlist/AAPL")
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}

    tickers = [i["ticker"] for i in (await client.get("/api/watchlist")).json()]
    assert "AAPL" not in tickers
    assert len(tickers) == 9


@pytest.mark.asyncio
async def test_delete_is_case_insensitive(client):
    resp = await client.delete("/api/watchlist/aapl")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_delete_missing_ticker_returns_404(client):
    resp = await client.delete("/api/watchlist/ZZZZ")
    assert resp.status_code == 404
