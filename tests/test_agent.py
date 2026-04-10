"""Tests for BinanceIQ agent components."""

import unittest
from agent import binance_client, analyzer
from agent.tools import TOOL_DECLARATIONS, execute_tool


class TestBinanceClient(unittest.TestCase):
    """Test Binance public API client."""

    def test_get_price_btc(self):
        result = binance_client.get_price("BTC")
        self.assertEqual(result["symbol"], "BTCUSDT")
        self.assertGreater(result["price"], 0)
        self.assertIn("price_change_pct", result)
        self.assertIn("volume_24h", result)

    def test_get_price_symbol_normalization(self):
        # Should handle various input formats
        r1 = binance_client.get_price("ETH")
        self.assertEqual(r1["symbol"], "ETHUSDT")

        r2 = binance_client.get_price("ethusdt")
        self.assertEqual(r2["symbol"], "ETHUSDT")

        r3 = binance_client.get_price("BTC/USDT")
        self.assertEqual(r3["symbol"], "BTCUSDT")

    def test_get_klines(self):
        klines = binance_client.get_klines("BTCUSDT", interval="1h", limit=10)
        self.assertEqual(len(klines), 10)
        self.assertIn("open", klines[0])
        self.assertIn("close", klines[0])
        self.assertIn("volume", klines[0])

    def test_get_top_movers(self):
        result = binance_client.get_top_movers(limit=5)
        self.assertIn("gainers", result)
        self.assertIn("losers", result)
        self.assertLessEqual(len(result["gainers"]), 5)

    def test_get_orderbook(self):
        result = binance_client.get_orderbook("BTCUSDT", limit=5)
        self.assertIn("bids", result)
        self.assertIn("asks", result)
        self.assertEqual(len(result["bids"]), 5)

    def test_invalid_symbol(self):
        with self.assertRaises(Exception):
            binance_client.get_price("INVALIDXYZ123")


class TestAnalyzer(unittest.TestCase):
    """Test technical analysis engine."""

    def setUp(self):
        self.candles = binance_client.get_klines("BTCUSDT", interval="1h", limit=200)

    def test_full_analysis(self):
        result = analyzer.analyze(self.candles)
        self.assertIn("indicators", result)
        self.assertIn("signals", result)
        self.assertIn("overall_sentiment", result)
        self.assertIn("current_price", result)

    def test_rsi_range(self):
        result = analyzer.analyze(self.candles, indicators=["rsi"])
        rsi = result["indicators"]["rsi"]["value"]
        self.assertGreaterEqual(rsi, 0)
        self.assertLessEqual(rsi, 100)

    def test_bollinger_ordering(self):
        result = analyzer.analyze(self.candles, indicators=["bollinger"])
        bb = result["indicators"]["bollinger_bands"]
        self.assertLess(bb["lower"], bb["middle"])
        self.assertLess(bb["middle"], bb["upper"])

    def test_macd_components(self):
        result = analyzer.analyze(self.candles, indicators=["macd"])
        macd = result["indicators"]["macd"]
        self.assertIn("macd", macd)
        self.assertIn("signal", macd)
        self.assertIn("histogram", macd)

    def test_empty_candles(self):
        result = analyzer.analyze([])
        self.assertIn("error", result)

    def test_sentiment_score(self):
        result = analyzer.analyze(self.candles)
        sentiment = result["overall_sentiment"]
        self.assertGreaterEqual(sentiment["score"], 0)
        self.assertLessEqual(sentiment["score"], 100)
        self.assertIn(sentiment["sentiment"], [
            "BULLISH", "SLIGHTLY BULLISH", "NEUTRAL", "SLIGHTLY BEARISH", "BEARISH"
        ])


class TestTools(unittest.TestCase):
    """Test tool declarations and executor."""

    def test_tool_declarations_complete(self):
        tool_names = {t["name"] for t in TOOL_DECLARATIONS}
        required = {"get_price", "get_klines", "technical_analysis", "get_top_movers", "get_orderbook", "compare_assets"}
        self.assertTrue(required.issubset(tool_names))

    def test_execute_get_price(self):
        result = execute_tool("get_price", {"symbol": "BTC"})
        data = __import__("json").loads(result)
        self.assertIn("price", data)

    def test_execute_unknown_tool(self):
        result = execute_tool("nonexistent", {})
        data = __import__("json").loads(result)
        self.assertIn("error", data)

    def test_execute_invalid_symbol(self):
        result = execute_tool("get_price", {"symbol": "INVALIDXYZ"})
        data = __import__("json").loads(result)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
