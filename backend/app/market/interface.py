"""Abstract market data provider interface."""

import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable, Iterable

logger = logging.getLogger(__name__)

# An async callable returning the tickers that should currently be tracked.
TickerSource = Callable[[], Awaitable[Iterable[str]]]

# Minimum seconds between ticker-source lookups (keeps DB reads cheap).
TICKER_REFRESH_INTERVAL = 1.0


def normalize_ticker(ticker: str) -> str:
    return ticker.strip().upper()


class MarketDataProvider(ABC):
    """Abstract base for market data providers.

    A provider tracks a set of tickers (the union of the watchlist and open
    positions) which can change at runtime, and writes prices for them into
    the shared price cache. Concrete providers implement ``start``/``stop``
    and react to ticker changes via ``_on_tickers_changed``.
    """

    def __init__(
        self,
        tickers: Iterable[str] = (),
        ticker_source: TickerSource | None = None,
    ):
        self._tickers: set[str] = {normalize_ticker(t) for t in tickers if t.strip()}
        self._ticker_source = ticker_source
        self._last_refresh = float("-inf")

    @property
    def tickers(self) -> set[str]:
        return set(self._tickers)

    def add_ticker(self, ticker: str) -> None:
        self.set_tickers(self._tickers | {normalize_ticker(ticker)})

    def remove_ticker(self, ticker: str) -> None:
        self.set_tickers(self._tickers - {normalize_ticker(ticker)})

    def set_tickers(self, tickers: Iterable[str]) -> None:
        """Replace the tracked set, notifying the subclass of the difference."""
        new = {normalize_ticker(t) for t in tickers if t.strip()}
        added = new - self._tickers
        removed = self._tickers - new
        self._tickers = new
        if added or removed:
            self._on_tickers_changed(added, removed)

    async def refresh_tickers(self, force: bool = False) -> None:
        """Re-read the tracked tickers from the ticker source (rate limited).

        Failures keep the current set: a transient DB error must not wipe it.
        """
        if self._ticker_source is None:
            return
        now = time.monotonic()
        if not force and now - self._last_refresh < TICKER_REFRESH_INTERVAL:
            return
        self._last_refresh = now
        try:
            tickers = list(await self._ticker_source())
        except Exception:
            logger.exception("Ticker source lookup failed; keeping current tickers")
            return
        self.set_tickers(tickers)

    def _on_tickers_changed(self, added: set[str], removed: set[str]) -> None:
        """Hook for subclasses; called after ``_tickers`` has been updated."""

    @abstractmethod
    async def start(self) -> None:
        """Start producing price updates."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop producing price updates."""
