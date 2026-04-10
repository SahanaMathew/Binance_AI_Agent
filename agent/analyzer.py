"""Technical analysis engine using pandas and ta library."""

import pandas as pd
import ta
from typing import Optional


def analyze(candles: list[dict], indicators: Optional[list[str]] = None) -> dict:
    """Run technical analysis on candlestick data.

    Args:
        candles: List of candle dicts from binance_client.get_klines()
        indicators: List of indicators to compute. If None, computes all.
                    Options: 'rsi', 'macd', 'bollinger', 'sma', 'ema', 'atr', 'obv'

    Returns:
        Dict with computed indicators and interpretation.
    """
    df = pd.DataFrame(candles)
    if df.empty:
        return {"error": "No candle data provided"}

    all_indicators = indicators or ["rsi", "macd", "bollinger", "sma", "ema", "atr", "obv"]
    result = {
        "current_price": df["close"].iloc[-1],
        "period_high": df["high"].max(),
        "period_low": df["low"].min(),
        "period_avg_volume": df["volume"].mean(),
        "candle_count": len(df),
        "indicators": {},
        "signals": [],
    }

    if "rsi" in all_indicators:
        rsi_series = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
        rsi_val = rsi_series.iloc[-1]
        result["indicators"]["rsi"] = {
            "value": round(rsi_val, 2),
            "interpretation": _interpret_rsi(rsi_val),
        }
        if rsi_val < 30:
            result["signals"].append("OVERSOLD (RSI < 30)")
        elif rsi_val > 70:
            result["signals"].append("OVERBOUGHT (RSI > 70)")

    if "macd" in all_indicators:
        macd_obj = ta.trend.MACD(df["close"])
        macd_val = macd_obj.macd().iloc[-1]
        signal_val = macd_obj.macd_signal().iloc[-1]
        hist_val = macd_obj.macd_diff().iloc[-1]
        prev_hist = macd_obj.macd_diff().iloc[-2] if len(df) > 1 else 0

        result["indicators"]["macd"] = {
            "macd": round(macd_val, 4),
            "signal": round(signal_val, 4),
            "histogram": round(hist_val, 4),
            "interpretation": _interpret_macd(macd_val, signal_val, hist_val),
        }
        if hist_val > 0 and prev_hist <= 0:
            result["signals"].append("BULLISH MACD CROSSOVER")
        elif hist_val < 0 and prev_hist >= 0:
            result["signals"].append("BEARISH MACD CROSSOVER")

    if "bollinger" in all_indicators:
        bb = ta.volatility.BollingerBands(df["close"], window=20, window_dev=2)
        upper = bb.bollinger_hband().iloc[-1]
        middle = bb.bollinger_mavg().iloc[-1]
        lower = bb.bollinger_lband().iloc[-1]
        price = df["close"].iloc[-1]
        bandwidth = (upper - lower) / middle * 100

        result["indicators"]["bollinger_bands"] = {
            "upper": round(upper, 4),
            "middle": round(middle, 4),
            "lower": round(lower, 4),
            "bandwidth_pct": round(bandwidth, 2),
            "price_position": _bb_position(price, upper, lower),
            "interpretation": _interpret_bollinger(price, upper, middle, lower),
        }
        if price > upper:
            result["signals"].append("PRICE ABOVE UPPER BOLLINGER BAND")
        elif price < lower:
            result["signals"].append("PRICE BELOW LOWER BOLLINGER BAND")

    if "sma" in all_indicators:
        sma_20 = df["close"].rolling(window=20).mean().iloc[-1]
        sma_50 = df["close"].rolling(window=50).mean().iloc[-1] if len(df) >= 50 else None
        price = df["close"].iloc[-1]

        sma_data = {"sma_20": round(sma_20, 4)}
        if sma_50:
            sma_data["sma_50"] = round(sma_50, 4)
            if sma_20 > sma_50:
                sma_data["trend"] = "BULLISH (SMA20 > SMA50)"
            else:
                sma_data["trend"] = "BEARISH (SMA20 < SMA50)"

        sma_data["price_vs_sma20"] = "ABOVE" if price > sma_20 else "BELOW"
        result["indicators"]["sma"] = sma_data

    if "ema" in all_indicators:
        ema_12 = df["close"].ewm(span=12).mean().iloc[-1]
        ema_26 = df["close"].ewm(span=26).mean().iloc[-1]
        result["indicators"]["ema"] = {
            "ema_12": round(ema_12, 4),
            "ema_26": round(ema_26, 4),
            "trend": "BULLISH" if ema_12 > ema_26 else "BEARISH",
        }

    if "atr" in all_indicators:
        atr_val = ta.volatility.AverageTrueRange(
            df["high"], df["low"], df["close"], window=14
        ).average_true_range().iloc[-1]
        price = df["close"].iloc[-1]
        result["indicators"]["atr"] = {
            "value": round(atr_val, 4),
            "pct_of_price": round(atr_val / price * 100, 2),
            "volatility": "HIGH" if atr_val / price > 0.03 else "MODERATE" if atr_val / price > 0.015 else "LOW",
        }

    if "obv" in all_indicators:
        obv_series = ta.volume.OnBalanceVolumeIndicator(df["close"], df["volume"]).on_balance_volume()
        obv_current = obv_series.iloc[-1]
        obv_prev = obv_series.iloc[-5] if len(obv_series) > 5 else obv_series.iloc[0]
        result["indicators"]["obv"] = {
            "current": round(obv_current, 2),
            "trend": "ACCUMULATION" if obv_current > obv_prev else "DISTRIBUTION",
        }

    # Overall sentiment
    result["overall_sentiment"] = _compute_sentiment(result["indicators"], result["signals"])

    return result


def _interpret_rsi(rsi: float) -> str:
    if rsi < 20:
        return "Extremely oversold — strong bounce potential"
    elif rsi < 30:
        return "Oversold — possible buying opportunity"
    elif rsi < 45:
        return "Mildly bearish"
    elif rsi < 55:
        return "Neutral"
    elif rsi < 70:
        return "Mildly bullish"
    elif rsi < 80:
        return "Overbought — caution advised"
    else:
        return "Extremely overbought — correction likely"


def _interpret_macd(macd: float, signal: float, histogram: float) -> str:
    if macd > signal and histogram > 0:
        return "Bullish — MACD above signal line with positive momentum"
    elif macd > signal and histogram < 0:
        return "Weakening bullish — momentum fading"
    elif macd < signal and histogram < 0:
        return "Bearish — MACD below signal line with negative momentum"
    else:
        return "Weakening bearish — potential reversal forming"


def _interpret_bollinger(price: float, upper: float, middle: float, lower: float) -> str:
    if price > upper:
        return "Price above upper band — overbought, possible reversal"
    elif price > middle:
        return "Price in upper half — bullish bias"
    elif price > lower:
        return "Price in lower half — bearish bias"
    else:
        return "Price below lower band — oversold, possible bounce"


def _bb_position(price: float, upper: float, lower: float) -> str:
    band_range = upper - lower
    if band_range == 0:
        return "N/A"
    position = (price - lower) / band_range * 100
    return f"{position:.1f}% (0%=lower, 100%=upper)"


def _compute_sentiment(indicators: dict, signals: list) -> dict:
    bullish = 0
    bearish = 0

    rsi = indicators.get("rsi", {})
    if rsi:
        val = rsi.get("value", 50)
        if val < 30:
            bullish += 1  # oversold = potential bullish
        elif val > 70:
            bearish += 1

    macd = indicators.get("macd", {})
    if macd:
        if macd.get("histogram", 0) > 0:
            bullish += 1
        else:
            bearish += 1

    ema = indicators.get("ema", {})
    if ema:
        if ema.get("trend") == "BULLISH":
            bullish += 1
        else:
            bearish += 1

    sma = indicators.get("sma", {})
    if sma:
        if sma.get("price_vs_sma20") == "ABOVE":
            bullish += 1
        else:
            bearish += 1

    obv = indicators.get("obv", {})
    if obv:
        if obv.get("trend") == "ACCUMULATION":
            bullish += 1
        else:
            bearish += 1

    total = bullish + bearish
    if total == 0:
        return {"sentiment": "NEUTRAL", "score": 50, "bullish_signals": 0, "bearish_signals": 0}

    score = round(bullish / total * 100)
    if score >= 70:
        sentiment = "BULLISH"
    elif score >= 55:
        sentiment = "SLIGHTLY BULLISH"
    elif score >= 45:
        sentiment = "NEUTRAL"
    elif score >= 30:
        sentiment = "SLIGHTLY BEARISH"
    else:
        sentiment = "BEARISH"

    return {
        "sentiment": sentiment,
        "score": score,
        "bullish_signals": bullish,
        "bearish_signals": bearish,
    }
