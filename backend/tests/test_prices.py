"""Tests for the in-memory price cache."""

from app.market.cache import PriceCache


def test_update_and_get():
    cache = PriceCache()
    cache.update("AAPL", 150.0)
    entry = cache.get("AAPL")
    assert entry is not None
    assert entry.price == 150.0


def test_first_update_sets_previous_price_to_current():
    cache = PriceCache()
    cache.update("AAPL", 150.0)
    entry = cache.get("AAPL")
    assert entry.previous_price == 150.0


def test_subsequent_update_tracks_previous_price():
    cache = PriceCache()
    cache.update("AAPL", 150.0)
    cache.update("AAPL", 155.0)
    entry = cache.get("AAPL")
    assert entry.price == 155.0
    assert entry.previous_price == 150.0


def test_get_nonexistent_returns_none():
    cache = PriceCache()
    assert cache.get("ZZZZZ") is None


def test_get_all_returns_list():
    cache = PriceCache()
    cache.update("AAPL", 150.0)
    all_prices = cache.get_all()
    assert len(all_prices) == 1
    assert all_prices[0].ticker == "AAPL"


def test_update_stores_timestamp():
    cache = PriceCache()
    cache.update("AAPL", 150.0)
    entry = cache.get("AAPL")
    assert entry.timestamp is not None
    assert len(entry.timestamp) > 0


def test_direction_up_down_flat():
    cache = PriceCache()
    cache.update("AAPL", 100.0)
    assert cache.update("AAPL", 101.0).direction == "up"
    assert cache.update("AAPL", 100.0).direction == "down"
    assert cache.update("AAPL", 100.0).direction == "flat"


def test_first_update_is_flat():
    assert PriceCache().update("AAPL", 50.0).direction == "flat"


def test_direction_consistent_with_rounded_prices():
    """A sub-cent move that rounds to the same price must report 'flat'."""
    cache = PriceCache()
    cache.update("AAPL", 100.001)
    u = cache.update("AAPL", 100.004)
    assert u.price == u.previous_price == 100.0
    assert u.direction == "flat"


def test_remove_forgets_ticker():
    cache = PriceCache()
    cache.update("AAPL", 1.0)
    cache.remove("AAPL")
    cache.remove("AAPL")  # idempotent
    assert cache.get("AAPL") is None


def test_legacy_prices_module_shares_single_cache():
    from app import prices
    from app.market.cache import price_cache

    assert prices.price_cache is price_cache


async def test_wait_for_update():
    cache = PriceCache()
    assert await cache.wait_for_update(timeout=0.05) is False


async def test_sse_events_contain_required_fields():
    import json

    from app.market.cache import price_cache
    from app.market.stream import _price_event_generator

    price_cache.update("SSETEST", 10.0)
    price_cache.update("SSETEST", 11.0)
    gen = _price_event_generator()
    try:
        for _ in range(len(price_cache.get_all())):
            event = await gen.__anext__()
            assert event["event"] == "price"
            data = json.loads(event["data"])
            if data["ticker"] == "SSETEST":
                assert set(data) == {"ticker", "price", "previous_price", "timestamp", "direction"}
                assert data["direction"] == "up"
                assert data["previous_price"] == 10.0
                break
        else:
            raise AssertionError("SSETEST event not streamed")
    finally:
        await gen.aclose()
        price_cache.remove("SSETEST")
