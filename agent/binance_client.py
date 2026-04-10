"""Binance public REST API client. No authentication required for market data."""

import time
import requests
from typing import Optional

BASE_URL = "https://api.binance.com/api/v3"


def _get(endpoint: str, params: Optional[dict] = None) -> dict | list:
    """Make a GET request to Binance public API."""
    resp = requests.get(f"{BASE_URL}/{endpoint}", params=params or {}, timeout=10)
    resp.raise_for_status()
    return resp.json()


def get_price(symbol: str) -> dict:
    """Get current price and 24h stats for a symbol.

    Args:
        symbol: Trading pair like 'BTCUSDT', 'ETHUSDT'

    Returns:
        Dict with price, volume, change, high, low, etc.
    """
    symbol = symbol.upper().replace("/", "")
    if not symbol.endswith("USDT"):
        symbol += "USDT"

    data = _get("ticker/24hr", {"symbol": symbol})
    return {
        "symbol": data["symbol"],
        "price": float(data["lastPrice"]),
        "price_change_pct": float(data["priceChangePercent"]),
        "high_24h": float(data["highPrice"]),
        "low_24h": float(data["lowPrice"]),
        "volume_24h": float(data["volume"]),
        "quote_volume_24h": float(data["quoteVolume"]),
        "weighted_avg_price": float(data["weightedAvgPrice"]),
        "open_price": float(data["openPrice"]),
        "trades_count": int(data["count"]),
    }


def get_klines(
    symbol: str,
    interval: str = "1h",
    limit: int = 100,
) -> list[dict]:
    """Get historical candlestick/kline data.

    Args:
        symbol: Trading pair like 'BTCUSDT'
        interval: Kline interval (1m, 5m, 15m, 1h, 4h, 1d, 1w)
        limit: Number of candles (max 1000)

    Returns:
        List of candle dicts with open, high, low, close, volume, timestamp.
    """
    symbol = symbol.upper().replace("/", "")
    if not symbol.endswith("USDT"):
        symbol += "USDT"

    data = _get("klines", {"symbol": symbol, "interval": interval, "limit": limit})
    candles = []
    for k in data:
        candles.append({
            "timestamp": k[0],
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),
            "close_time": k[6],
            "quote_volume": float(k[7]),
            "trades": int(k[8]),
        })
    return candles


def get_top_movers(limit: int = 10) -> list[dict]:
    """Get top gaining and losing coins in the last 24h.

    Args:
        limit: Number of top movers to return per direction

    Returns:
        Dict with 'gainers' and 'losers' lists.
    """
    tickers = _get("ticker/24hr")

    # Filter USDT pairs with meaningful volume
    usdt_pairs = [
        t for t in tickers
        if t["symbol"].endswith("USDT")
        and float(t["quoteVolume"]) > 1_000_000  # >$1M daily volume
    ]

    sorted_by_change = sorted(
        usdt_pairs, key=lambda x: float(x["priceChangePercent"]), reverse=True
    )

    def format_ticker(t: dict) -> dict:
        return {
            "symbol": t["symbol"],
            "price": float(t["lastPrice"]),
            "change_pct": float(t["priceChangePercent"]),
            "volume_usd": round(float(t["quoteVolume"]), 2),
        }

    return {
        "gainers": [format_ticker(t) for t in sorted_by_change[:limit]],
        "losers": [format_ticker(t) for t in sorted_by_change[-limit:][::-1]],
    }


def get_orderbook(symbol: str, limit: int = 10) -> dict:
    """Get current order book depth.

    Args:
        symbol: Trading pair
        limit: Number of levels (5, 10, 20, 50, 100)

    Returns:
        Dict with bids and asks.
    """
    symbol = symbol.upper().replace("/", "")
    if not symbol.endswith("USDT"):
        symbol += "USDT"

    data = _get("depth", {"symbol": symbol, "limit": limit})
    return {
        "symbol": symbol,
        "bids": [{"price": float(b[0]), "qty": float(b[1])} for b in data["bids"]],
        "asks": [{"price": float(a[0]), "qty": float(a[1])} for a in data["asks"]],
        "bid_total": sum(float(b[0]) * float(b[1]) for b in data["bids"]),
        "ask_total": sum(float(a[0]) * float(a[1]) for a in data["asks"]),
    }
