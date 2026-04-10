"""Tool definitions for Groq function-calling."""

import json
from agent import binance_client, analyzer

# Tool schemas for Groq function-calling
TOOL_DECLARATIONS = [
    {
        "name": "get_price",
        "description": "Get the current price and 24-hour statistics for a cryptocurrency. Returns price, 24h change%, high, low, volume, and trade count.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "The cryptocurrency trading pair symbol (e.g., 'BTC', 'BTCUSDT', 'ETH'). USDT is appended automatically if not included."
                }
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "get_klines",
        "description": "Get historical candlestick (OHLCV) data for a cryptocurrency. Useful for analyzing price trends over time.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "The trading pair symbol (e.g., 'BTCUSDT', 'ETH')"
                },
                "interval": {
                    "type": "string",
                    "description": "Candlestick interval: 1m, 5m, 15m, 1h, 4h, 1d, 1w",
                    "enum": ["1m", "5m", "15m", "1h", "4h", "1d", "1w"]
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of candles to fetch (default 100, max 1000)"
                }
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "technical_analysis",
        "description": "Run technical analysis on a cryptocurrency. Computes RSI, MACD, Bollinger Bands, SMA, EMA, ATR, and OBV indicators. Returns signals and overall sentiment.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "The trading pair symbol (e.g., 'BTCUSDT', 'ETH')"
                },
                "interval": {
                    "type": "string",
                    "description": "Timeframe for analysis: 1h, 4h, 1d",
                    "enum": ["1h", "4h", "1d"]
                },
                "indicators": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Specific indicators to compute. Options: rsi, macd, bollinger, sma, ema, atr, obv. If omitted, all are computed."
                }
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "get_top_movers",
        "description": "Get the top gaining and losing cryptocurrencies in the last 24 hours. Only includes pairs with >$1M daily volume.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Number of top movers to return per direction (default 10)"
                }
            }
        }
    },
    {
        "name": "get_orderbook",
        "description": "Get the current order book (bid/ask depth) for a cryptocurrency. Useful for understanding supply/demand and support/resistance levels.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "The trading pair symbol (e.g., 'BTCUSDT', 'ETH')"
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of price levels to fetch. Valid values: 5, 10, 20, 50, 100"
                }
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "compare_assets",
        "description": "Compare two or more cryptocurrencies side by side. Returns price, performance, volume, and technical indicators for each.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbols": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of cryptocurrency symbols to compare (e.g., ['BTC', 'ETH', 'SOL'])"
                },
                "interval": {
                    "type": "string",
                    "description": "Timeframe for comparison: 1h, 4h, 1d",
                    "enum": ["1h", "4h", "1d"]
                }
            },
            "required": ["symbols"]
        }
    }
]


def execute_tool(name: str, args: dict) -> str:
    """Execute a tool by name with given arguments and return JSON result."""
    try:
        if name == "get_price":
            result = binance_client.get_price(args["symbol"])

        elif name == "get_klines":
            result = binance_client.get_klines(
                symbol=args["symbol"],
                interval=args.get("interval", "1h"),
                limit=args.get("limit", 100),
            )

        elif name == "technical_analysis":
            candles = binance_client.get_klines(
                symbol=args["symbol"],
                interval=args.get("interval", "1h"),
                limit=200,
            )
            result = analyzer.analyze(
                candles,
                indicators=args.get("indicators"),
            )

        elif name == "get_top_movers":
            result = binance_client.get_top_movers(
                limit=args.get("limit", 10),
            )

        elif name == "get_orderbook":
            result = binance_client.get_orderbook(
                symbol=args["symbol"],
                limit=args.get("limit", 10),
            )

        elif name == "compare_assets":
            symbols = args["symbols"]
            interval = args.get("interval", "1h")
            comparison = {}
            for sym in symbols:
                price_data = binance_client.get_price(sym)
                candles = binance_client.get_klines(sym, interval=interval, limit=200)
                ta_data = analyzer.analyze(candles)
                comparison[sym.upper()] = {
                    "price": price_data,
                    "technical_analysis": ta_data,
                }
            result = comparison

        else:
            result = {"error": f"Unknown tool: {name}"}

    except Exception as e:
        result = {"error": f"Tool '{name}' failed: {str(e)}"}

    return json.dumps(result, default=str)
