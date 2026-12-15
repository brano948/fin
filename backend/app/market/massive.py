"""Massive (Polygon.io) REST API client for real market data."""

import asyncio
import logging
import os

import httpx

from app.market.cache import price_cache
from app.market.interface import MarketDataProvider

logger = logging.getLogger(__name__)

POLYGON_BASE_URL = "https://api.polygon.io"
SNAPSHOT_PATH = "/v2/snapshot/locale/us/markets/stocks/tickers"
DEFAULT_POLL_INTERVAL = 15  # seconds (free tier: 5 calls/min)


def parse_snapshot(data: dict) -> dict[str, float]:
    """Parse a Polygon multi-ticker snapshot response into {ticker: price}.

    Uses the last trade price, falling back to the latest minute bar close and
    then the day close. Entries without a usable positive price are skipped.
    """
    prices: dict[str, float] = {}
    if not isinstance(data, dict):
        return prices
    for item in data.get("tickers") or []:
        if not isinstance(item, dict):
            continue
        ticker = item.get("ticker")
        if not ticker:
            continue
        candidates = (
            (item.get("lastTrade") or {}).get("p"),
            (item.get("min") or {}).get("c"),
            (item.get("day") or {}).get("c"),
        )
        for raw in candidates:
            try:
                price = float(raw)
            except (TypeError, ValueError):
                continue
            if price > 0:
                prices[ticker] = price
                break
    return prices


class MassiveClient(MarketDataProvider):
    """Polls Polygon.io REST API for live market data."""

    def __init__(self, tickers=(), ticker_source=None, api_key: str | None = None):
        super().__init__(tickers, ticker_source)
        self._api_key = api_key if api_key is not None else os.environ["MASSIVE_API_KEY"]
        self._poll_interval = float(
            os.environ.get("MASSIVE_POLL_INTERVAL", DEFAULT_POLL_INTERVAL)
        )
        self._task: asyncio.Task | None = None
        self._client: httpx.AsyncClient | None = None

    def _on_tickers_changed(self, added: set[str], removed: set[str]) -> None:
        for t in removed:
            price_cache.remove(t)

    async def start(self) -> None:
        self._client = httpx.AsyncClient(timeout=10.0)
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _run(self) -> None:
        """Poll loop. Never dies on a bad poll."""
        while True:
            try:
                await self.refresh_tickers(force=True)
                await self._poll()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Massive poll iteration failed")
            await asyncio.sleep(self._poll_interval)

    async def _poll(self) -> None:
        """Fetch latest prices for all tracked tickers from the snapshot endpoint."""
        tickers = sorted(self._tickers)
        if not tickers or self._client is None:
            return
        params = {"tickers": ",".join(tickers), "apiKey": self._api_key}

        try:
            resp = await self._client.get(POLYGON_BASE_URL + SNAPSHOT_PATH, params=params)
            resp.raise_for_status()
            data = resp.json()
        except (httpx.HTTPError, ValueError) as e:
            # Don't log the exception text verbatim for HTTP errors: the request
            # URL (which carries the API key) is part of httpx's message.
            logger.error("Massive API poll failed: %s", type(e).__name__)
            return

        wanted = set(tickers)
        for ticker, price in parse_snapshot(data).items():
            if ticker in wanted:
                price_cache.update(ticker, price)
