"""Tests for the GBM market data simulator."""

import math

import numpy as np
import pytest

from app.market.simulator import (
    TICKER_CONFIG,
    TECH_TICKERS,
    FINANCE_TICKERS,
    _build_correlation_matrix,
    Simulator,
)


def test_ticker_config_has_required_fields():
    for ticker, cfg in TICKER_CONFIG.items():
        assert "seed" in cfg, f"{ticker} missing seed"
        assert "drift" in cfg, f"{ticker} missing drift"
        assert "vol" in cfg, f"{ticker} missing vol"
        assert cfg["seed"] > 0, f"{ticker} seed must be positive"
        assert cfg["vol"] > 0, f"{ticker} volatility must be positive"


def test_correlation_matrix_is_symmetric():
    tickers = list(TICKER_CONFIG.keys())
    corr = _build_correlation_matrix(tickers)
    np.testing.assert_array_almost_equal(corr, corr.T)


def test_correlation_matrix_has_ones_on_diagonal():
    tickers = list(TICKER_CONFIG.keys())
    corr = _build_correlation_matrix(tickers)
    np.testing.assert_array_almost_equal(np.diag(corr), np.ones(len(tickers)))


def test_correlation_matrix_tech_cluster():
    tickers = list(TICKER_CONFIG.keys())
    corr = _build_correlation_matrix(tickers)
    # Find two tech tickers
    i = tickers.index("AAPL")
    j = tickers.index("GOOGL")
    assert corr[i, j] == 0.6


def test_correlation_matrix_finance_cluster():
    tickers = list(TICKER_CONFIG.keys())
    corr = _build_correlation_matrix(tickers)
    i = tickers.index("JPM")
    j = tickers.index("V")
    assert corr[i, j] == 0.5


def test_correlation_matrix_cross_sector():
    tickers = list(TICKER_CONFIG.keys())
    corr = _build_correlation_matrix(tickers)
    i = tickers.index("AAPL")
    j = tickers.index("JPM")
    assert corr[i, j] == 0.2


def test_correlation_matrix_is_positive_definite():
    """A valid correlation matrix must be positive definite for Cholesky."""
    tickers = list(TICKER_CONFIG.keys())
    corr = _build_correlation_matrix(tickers)
    # Cholesky will raise if not positive definite
    np.linalg.cholesky(corr)


def test_simulator_initializes_with_seed_prices():
    sim = Simulator()
    for ticker, cfg in TICKER_CONFIG.items():
        assert sim._prices[ticker] == cfg["seed"]


def test_simulator_step_produces_valid_prices():
    sim = Simulator()
    sim._step()
    for ticker in TICKER_CONFIG:
        assert sim._prices[ticker] >= 0.01, f"{ticker} price below floor"


def test_simulator_step_changes_prices():
    """After stepping, at least some prices should have changed."""
    sim = Simulator()
    before = dict(sim._prices)
    sim._step()
    changed = sum(1 for t in TICKER_CONFIG if sim._prices[t] != before[t])
    assert changed > 0, "No prices changed after step"


def test_simulator_price_floor():
    """Prices should never go below 0.01."""
    sim = Simulator()
    # Force very low prices
    for ticker in sim._prices:
        sim._prices[ticker] = 0.02
    sim._step()
    for ticker in sim._prices:
        assert sim._prices[ticker] >= 0.01


# --- GBM math ---------------------------------------------------------------


def test_gbm_step_matches_formula(monkeypatch):
    """With no events, one step equals S * (1 + mu*dt + sigma*sqrt(dt)*Z)."""
    sim = Simulator(tickers=["AAPL"])
    monkeypatch.setattr("app.market.simulator.random.random", lambda: 1.0)  # no event
    z = 0.7
    monkeypatch.setattr(
        "app.market.simulator.np.random.standard_normal", lambda n: np.array([z])
    )
    cfg = TICKER_CONFIG["AAPL"]
    expected = cfg["seed"] * (1 + cfg["drift"] * sim._dt + cfg["vol"] * math.sqrt(sim._dt) * z)
    sim._step()
    assert sim._prices["AAPL"] == pytest.approx(expected)


def test_gbm_log_return_statistics():
    """Many single-ticker steps: log returns have ~0 mean and sigma*sqrt(dt) std."""
    np.random.seed(1234)
    import app.market.simulator as simmod

    original = simmod.EVENT_PROBABILITY
    simmod.EVENT_PROBABILITY = 0.0
    try:
        sim = Simulator(tickers=["AAPL"])
        prev = sim._prices["AAPL"]
        rets = []
        for _ in range(20000):
            sim._step()
            cur = sim._prices["AAPL"]
            rets.append(math.log(cur / prev))
            prev = cur
    finally:
        simmod.EVENT_PROBABILITY = original
    expected_std = TICKER_CONFIG["AAPL"]["vol"] * math.sqrt(sim._dt)
    assert np.std(rets) == pytest.approx(expected_std, rel=0.05)
    assert abs(np.mean(rets)) < 5 * expected_std / math.sqrt(len(rets))


def test_random_event_moves_price_two_to_five_percent(monkeypatch):
    sim = Simulator(tickers=["AAPL"])
    monkeypatch.setattr("app.market.simulator.random.random", lambda: 0.0)  # always event
    monkeypatch.setattr("app.market.simulator.random.uniform", lambda a, b: 0.04)
    monkeypatch.setattr("app.market.simulator.random.choice", lambda seq: 1)
    monkeypatch.setattr(
        "app.market.simulator.np.random.standard_normal", lambda n: np.zeros(n)
    )
    before = sim._prices["AAPL"]
    sim._step()
    assert sim._prices["AAPL"] / before == pytest.approx(1.04, rel=1e-3)


def test_seed_prices_are_realistic():
    assert 150 < TICKER_CONFIG["AAPL"]["seed"] < 250
    assert 150 < TICKER_CONFIG["GOOGL"]["seed"] < 250


def test_correlated_moves_tech_more_than_cross_sector(monkeypatch):
    np.random.seed(7)
    # Events (2-5% jumps) are independent per ticker and dwarf the tiny GBM
    # steps, so exclude them when measuring the diffusion correlation.
    monkeypatch.setattr("app.market.simulator.EVENT_PROBABILITY", 0.0)
    sim = Simulator(tickers=["AAPL", "GOOGL", "JPM"])
    cols = {t: [] for t in sim._order}
    prev = dict(sim._prices)
    for _ in range(4000):
        sim._step()
        for t in cols:
            cols[t].append(math.log(sim._prices[t] / prev[t]))
            prev[t] = sim._prices[t]
    tech = np.corrcoef(cols["AAPL"], cols["GOOGL"])[0, 1]
    cross = np.corrcoef(cols["AAPL"], cols["JPM"])[0, 1]
    assert tech > cross
    assert tech > 0.4


# --- Dynamic tickers ----------------------------------------------------------


def test_simulator_add_unknown_ticker_gets_price_and_steps():
    sim = Simulator(tickers=["AAPL"])
    sim.add_ticker("pypl")
    assert "PYPL" in sim.tickers
    assert sim._prices["PYPL"] > 0
    sim._step()
    assert sim._prices["PYPL"] >= 0.01


def test_simulator_remove_ticker_stops_tracking_and_clears_cache():
    from app.market.cache import price_cache

    sim = Simulator(tickers=["AAPL", "MSFT"])
    price_cache.update("MSFT", 420.0)
    sim.remove_ticker("MSFT")
    assert "MSFT" not in sim.tickers
    assert "MSFT" not in sim._prices
    assert price_cache.get("MSFT") is None
    sim._step()  # must not raise with a rebuilt correlation matrix
    assert set(sim._prices) == {"AAPL"}


def test_simulator_all_tickers_removed_is_safe():
    sim = Simulator(tickers=["AAPL"])
    sim.remove_ticker("AAPL")
    sim._step()


async def test_simulator_syncs_from_ticker_source():
    wanted = ["AAPL", "NEWCO"]

    async def source():
        return wanted

    sim = Simulator(tickers=["AAPL", "MSFT"], ticker_source=source)
    await sim.refresh_tickers(force=True)
    assert sim.tickers == {"AAPL", "NEWCO"}


async def test_ticker_source_failure_keeps_current_tickers():
    async def source():
        raise RuntimeError("db down")

    sim = Simulator(tickers=["AAPL"], ticker_source=source)
    await sim.refresh_tickers(force=True)
    assert sim.tickers == {"AAPL"}


async def test_simulator_start_stop_writes_to_cache():
    from app.market.cache import price_cache

    sim = Simulator(tickers=["AAPL"])
    await sim.start()
    try:
        assert price_cache.get("AAPL") is not None
    finally:
        await sim.stop()
    assert sim._task is None
