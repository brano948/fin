"""Environment-driven market data provider selection."""

import os

from app.market.interface import MarketDataProvider


async def db_ticker_source() -> list[str]:
    """Union of watchlist and open-position tickers from the database."""
    from app.database import get_db

    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT ticker FROM watchlist WHERE user_id = 'default' "
            "UNION SELECT ticker FROM positions WHERE user_id = 'default' AND quantity > 0"
        )
        return [r["ticker"] for r in await cur.fetchall() if r["ticker"]]
    finally:
        await db.close()


def create_provider() -> MarketDataProvider:
    """Create the appropriate provider based on environment.

    Massive is used only when MASSIVE_API_KEY is non-empty; otherwise the
    simulator. Both track the union of watchlist and position tickers.
    """
    api_key = os.environ.get("MASSIVE_API_KEY", "").strip()

    if api_key:
        from app.database import DEFAULT_TICKERS
        from app.market.massive import MassiveClient

        return MassiveClient(
            tickers=DEFAULT_TICKERS, ticker_source=db_ticker_source, api_key=api_key
        )

    from app.market.simulator import Simulator

    return Simulator(ticker_source=db_ticker_source)
