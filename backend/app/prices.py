"""Backwards-compatible alias for the shared price cache.

The single source of truth is ``app.market.cache``; this module re-exports it
so there is exactly one cache instance in the process.
"""

from app.market.cache import PriceCache, price_cache

__all__ = ["PriceCache", "price_cache"]
