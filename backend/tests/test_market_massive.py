"""Tests for the Massive client, provider selection and interface conformance."""

import httpx
import pytest

from app.market.cache import price_cache
from app.market.interface import MarketDataProvider
from app.market.massive import MassiveClient, parse_snapshot
from app.market.provider import create_provider
from app.market.simulator import Simulator

SNAPSHOT = {
    "status": "OK",
    "tickers": [
        {"ticker": "AAPL", "lastTrade": {"p": 191.25}, "day": {"c": 190.0}},
        {"ticker": "MSFT", "min": {"c": 421.5}},  # no lastTrade -> minute bar
        {"ticker": "TSLA", "day": {"c": 251.0}},  # only day close
        {"ticker": "BAD", "lastTrade": {"p": None}},  # unusable
        {"ticker": "ZERO", "lastTrade": {"p": 0}},  # non-positive
        {"lastTrade": {"p": 5.0}},  # no ticker
    ],
}


def test_parse_snapshot_extracts_prices_with_fallbacks():
    assert parse_snapshot(SNAPSHOT) == {"AAPL": 191.25, "MSFT": 421.5, "TSLA": 251.0}


@pytest.mark.parametrize("bad", [None, [], {}, {"tickers": None}, {"tickers": ["x", 1]}])
def test_parse_snapshot_tolerates_malformed_payloads(bad):
    assert parse_snapshot(bad) == {}


def _client_with(handler, tickers=("AAPL", "MSFT")):
    c = MassiveClient(tickers=tickers, api_key="secret-key")
    c._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return c


async def test_poll_updates_cache_for_tracked_tickers_only():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["tickers"] = request.url.params["tickers"]
        seen["key"] = request.url.params["apiKey"]
        return httpx.Response(200, json=SNAPSHOT)

    c = _client_with(handler)
    await c._poll()
    assert seen == {"tickers": "AAPL,MSFT", "key": "secret-key"}
    assert price_cache.get("AAPL").price == 191.25
    assert price_cache.get("MSFT").price == 421.5
    assert price_cache.get("TSLA") is None  # not tracked
    await c._client.aclose()


async def test_poll_http_error_does_not_raise_or_leak_key(caplog):
    def handler(request):
        return httpx.Response(429)

    c = _client_with(handler)
    await c._poll()
    assert "secret-key" not in caplog.text
    await c._client.aclose()


async def test_poll_invalid_json_does_not_raise():
    c = _client_with(lambda r: httpx.Response(200, content=b"not json"))
    await c._poll()
    await c._client.aclose()


async def test_poll_skipped_when_no_tickers():
    called = []
    c = _client_with(lambda r: called.append(r) or httpx.Response(200, json={}), tickers=())
    await c._poll()
    assert called == []
    await c._client.aclose()


def test_massive_tracks_runtime_ticker_changes():
    c = MassiveClient(tickers=["AAPL"], api_key="k")
    c.add_ticker("nvda")
    assert c.tickers == {"AAPL", "NVDA"}
    c.remove_ticker("AAPL")
    assert c.tickers == {"NVDA"}


def test_poll_interval_default_is_free_tier(monkeypatch):
    monkeypatch.delenv("MASSIVE_POLL_INTERVAL", raising=False)
    assert MassiveClient(api_key="k")._poll_interval == 15


# --- provider selection / interface -------------------------------------------


@pytest.mark.parametrize("value", [None, "", "   "])
def test_empty_key_selects_simulator(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    else:
        monkeypatch.setenv("MASSIVE_API_KEY", value)
    assert isinstance(create_provider(), Simulator)


def test_nonempty_key_selects_massive(monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "abc")
    assert isinstance(create_provider(), MassiveClient)


@pytest.mark.parametrize("cls", [Simulator, MassiveClient])
def test_implementations_conform_to_interface(cls):
    assert issubclass(cls, MarketDataProvider)
    for name in ("start", "stop", "add_ticker", "remove_ticker", "set_tickers", "tickers"):
        assert hasattr(cls, name)


def test_interface_is_abstract():
    with pytest.raises(TypeError):
        MarketDataProvider()
