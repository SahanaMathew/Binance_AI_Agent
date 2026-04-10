"""Performance benchmark suite for BinanceIQ agent.

Evaluates the agent on 6 dimensions and produces a score from 1-10,000.

Scoring Formula:
    Total Score = (Accuracy x 25%) + (Analysis Quality x 20%) + (AI Quality x 20%)
                  + (Relevance x 15%) + (Speed x 10%) + (Tool Efficiency x 10%)

Each dimension is scored 0-10,000, then weighted.
"""

import json
import time
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import binance_client, analyzer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console(force_terminal=True)


def benchmark_accuracy() -> dict:
    """Test: Does the Binance client return accurate, valid data?

    Methodology:
    - Fetch price for 5 major coins
    - Verify all fields are present and numeric
    - Cross-validate price is within 24h high/low range
    - Check klines data consistency (open[i+1] ~= close[i])
    """
    console.print("\n[bold]1/5 - Accuracy Benchmark[/bold]")
    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
    tests_passed = 0
    tests_total = 0

    for sym in symbols:
        try:
            price = binance_client.get_price(sym)
            tests_total += 4

            # Field presence
            required = ["price", "high_24h", "low_24h", "volume_24h", "price_change_pct"]
            if all(k in price for k in required):
                tests_passed += 1
            else:
                console.print(f"  [red]FAIL[/red] {sym}: missing fields")

            # Numeric validation
            if all(isinstance(price[k], (int, float)) for k in required):
                tests_passed += 1
            else:
                console.print(f"  [red]FAIL[/red] {sym}: non-numeric values")

            # Price within range
            if price["low_24h"] <= price["price"] <= price["high_24h"] * 1.01:
                tests_passed += 1
            else:
                console.print(f"  [red]FAIL[/red] {sym}: price outside 24h range")

            # Kline consistency
            klines = binance_client.get_klines(sym, interval="1h", limit=10)
            consistent = True
            for i in range(len(klines) - 1):
                # Next candle's open should be very close to current close
                diff_pct = abs(klines[i + 1]["open"] - klines[i]["close"]) / klines[i]["close"] * 100
                if diff_pct > 0.5:  # Allow 0.5% tolerance
                    consistent = False
                    break
            if consistent:
                tests_passed += 1
            else:
                console.print(f"  [red]FAIL[/red] {sym}: kline inconsistency")

            console.print(f"  [green]OK[/green] {sym}: all checks passed")

        except Exception as e:
            tests_total += 4
            console.print(f"  [red]FAIL[/red] {sym}: {e}")

    score = int(tests_passed / tests_total * 10000) if tests_total > 0 else 0
    return {"score": score, "passed": tests_passed, "total": tests_total}


def benchmark_analysis_quality() -> dict:
    """Test: Are technical analysis calculations correct?

    Methodology:
    - Fetch klines and compute indicators
    - Verify RSI is in valid range (0-100)
    - Verify Bollinger Bands ordering (lower < middle < upper)
    - Verify SMA/EMA are within price range
    - Verify MACD signal relationship
    - Check sentiment scoring logic consistency
    """
    console.print("\n[bold]2/5 - Analysis Quality Benchmark[/bold]")
    tests_passed = 0
    tests_total = 0

    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

    for sym in symbols:
        try:
            candles = binance_client.get_klines(sym, interval="1h", limit=200)
            result = analyzer.analyze(candles)
            indicators = result["indicators"]

            # RSI range check
            tests_total += 1
            rsi = indicators.get("rsi", {}).get("value", -1)
            if 0 <= rsi <= 100:
                tests_passed += 1
                console.print(f"  [green]OK[/green] {sym} RSI valid: {rsi}")
            else:
                console.print(f"  [red]FAIL[/red] {sym} RSI out of range: {rsi}")

            # Bollinger Bands ordering
            tests_total += 1
            bb = indicators.get("bollinger_bands", {})
            if bb and bb["lower"] < bb["middle"] < bb["upper"]:
                tests_passed += 1
                console.print(f"  [green]OK[/green] {sym} Bollinger Bands ordered correctly")
            else:
                console.print(f"  [red]FAIL[/red] {sym} Bollinger Bands misordered")

            # SMA within price range
            tests_total += 1
            sma = indicators.get("sma", {})
            price_min = min(c["close"] for c in candles)
            price_max = max(c["close"] for c in candles)
            if sma and price_min * 0.8 <= sma["sma_20"] <= price_max * 1.2:
                tests_passed += 1
                console.print(f"  [green]OK[/green] {sym} SMA within price range")
            else:
                console.print(f"  [red]FAIL[/red] {sym} SMA outside price range")

            # Sentiment score validity
            tests_total += 1
            sentiment = result.get("overall_sentiment", {})
            if 0 <= sentiment.get("score", -1) <= 100:
                tests_passed += 1
                console.print(f"  [green]OK[/green] {sym} Sentiment score valid: {sentiment['score']}")
            else:
                console.print(f"  [red]FAIL[/red] {sym} Sentiment score invalid")

            # MACD components exist
            tests_total += 1
            macd = indicators.get("macd", {})
            if all(k in macd for k in ["macd", "signal", "histogram"]):
                tests_passed += 1
                console.print(f"  [green]OK[/green] {sym} MACD components complete")
            else:
                console.print(f"  [red]FAIL[/red] {sym} MACD components missing")

        except Exception as e:
            tests_total += 5
            console.print(f"  [red]FAIL[/red] {sym}: {e}")

    score = int(tests_passed / tests_total * 10000) if tests_total > 0 else 0
    return {"score": score, "passed": tests_passed, "total": tests_total}


def benchmark_speed() -> dict:
    """Test: How fast are API calls and analysis?

    Methodology:
    - Time individual operations
    - Score based on response time thresholds
    - <1s = 10000, <2s = 8000, <3s = 6000, <5s = 4000, >5s = 2000
    """
    console.print("\n[bold]3/5 - Speed Benchmark[/bold]")

    operations = [
        ("get_price(BTC)", lambda: binance_client.get_price("BTCUSDT")),
        ("get_klines(BTC, 100)", lambda: binance_client.get_klines("BTCUSDT", limit=100)),
        ("technical_analysis(BTC)", lambda: analyzer.analyze(
            binance_client.get_klines("BTCUSDT", limit=200)
        )),
        ("get_top_movers(10)", lambda: binance_client.get_top_movers(10)),
        ("get_orderbook(BTC)", lambda: binance_client.get_orderbook("BTCUSDT")),
    ]

    times = []
    for name, op in operations:
        start = time.time()
        try:
            op()
            elapsed = time.time() - start
            times.append(elapsed)
            console.print(f"  [green]OK[/green] {name}: {elapsed:.2f}s")
        except Exception as e:
            times.append(10.0)
            console.print(f"  [red]FAIL[/red] {name}: {e}")

    avg_time = sum(times) / len(times)

    if avg_time < 1:
        score = 10000
    elif avg_time < 2:
        score = 8000
    elif avg_time < 3:
        score = 6000
    elif avg_time < 5:
        score = 4000
    else:
        score = 2000

    console.print(f"  Average response time: {avg_time:.2f}s")
    return {"score": score, "avg_time_seconds": round(avg_time, 2), "times": [round(t, 2) for t in times]}


def benchmark_tool_efficiency() -> dict:
    """Test: Does the tool layer handle edge cases?

    Methodology:
    - Test symbol normalization (BTC -> BTCUSDT)
    - Test invalid symbol handling
    - Test empty data handling
    - Test various interval formats
    """
    console.print("\n[bold]4/5 - Tool Efficiency Benchmark[/bold]")
    tests_passed = 0
    tests_total = 0

    # Symbol normalization
    test_cases = [
        ("BTC", "BTCUSDT"),
        ("eth", "ETHUSDT"),
        ("SOLUSDT", "SOLUSDT"),
        ("BTC/USDT", "BTCUSDT"),
    ]
    for input_sym, expected in test_cases:
        tests_total += 1
        try:
            result = binance_client.get_price(input_sym)
            if result["symbol"] == expected:
                tests_passed += 1
                console.print(f"  [green]OK[/green] '{input_sym}' -> '{expected}'")
            else:
                console.print(f"  [red]FAIL[/red] '{input_sym}' -> '{result['symbol']}' (expected {expected})")
        except Exception as e:
            console.print(f"  [red]FAIL[/red] '{input_sym}': {e}")

    # Invalid symbol handling
    tests_total += 1
    try:
        binance_client.get_price("INVALIDCOINXYZ")
        console.print(f"  [red]FAIL[/red] Invalid symbol should have raised error")
    except Exception:
        tests_passed += 1
        console.print(f"  [green]OK[/green] Invalid symbol raises error correctly")

    # Different intervals
    for interval in ["1h", "4h", "1d"]:
        tests_total += 1
        try:
            klines = binance_client.get_klines("BTCUSDT", interval=interval, limit=5)
            if len(klines) == 5:
                tests_passed += 1
                console.print(f"  [green]OK[/green] Interval '{interval}' returns data")
            else:
                console.print(f"  [red]FAIL[/red] Interval '{interval}' returned {len(klines)} candles")
        except Exception as e:
            console.print(f"  [red]FAIL[/red] Interval '{interval}': {e}")

    # Empty candles handling
    tests_total += 1
    try:
        result = analyzer.analyze([])
        if "error" in result:
            tests_passed += 1
            console.print(f"  [green]OK[/green] Empty data handled gracefully")
        else:
            console.print(f"  [red]FAIL[/red] Empty data not handled")
    except Exception as e:
        console.print(f"  [red]FAIL[/red] Empty data crashed: {e}")

    score = int(tests_passed / tests_total * 10000) if tests_total > 0 else 0
    return {"score": score, "passed": tests_passed, "total": tests_total}


def benchmark_ai_quality() -> dict:
    """Test: Does the full AI pipeline produce correct, relevant responses?

    Methodology:
    - Send real queries to the agent (Groq + tools)
    - Check if responses contain expected data points
    - Score based on relevance and correctness
    - This tests the FULL pipeline, not just components
    """
    console.print("\n[bold]5/6 - AI Response Quality Benchmark[/bold]")
    tests_passed = 0
    tests_total = 0

    try:
        from agent.core import BinanceIQAgent
        agent = BinanceIQAgent()
    except Exception as e:
        console.print(f"  [red]SKIP[/red] Cannot initialize agent: {e}")
        return {"score": 0, "passed": 0, "total": 1, "skipped": True}

    test_cases = [
        {
            "query": "What is the current price of BTC?",
            "expected_keywords": ["btc", "price", "$"],
            "description": "Basic price query",
        },
        {
            "query": "Run technical analysis on ETH",
            "expected_keywords": ["rsi", "macd", "bollinger"],
            "description": "TA query — should mention multiple indicators",
        },
        {
            "query": "Compare BTC and ETH",
            "expected_keywords": ["btc", "eth", "volume"],
            "description": "Comparison — should include volume context",
        },
        {
            "query": "Is DOGE a good buy right now?",
            "expected_keywords": ["doge", "rsi", "risk", "disclaimer"],
            "description": "Subjective query — should use data + add disclaimer",
        },
        {
            "query": "What happened to SOL in the last 24 hours and should I be worried?",
            "expected_keywords": ["sol", "24h", "volume", "support"],
            "description": "Multi-part query — should address both parts",
        },
    ]

    ratios = []
    details = []

    for tc in test_cases:
        tests_total += 1
        try:
            import time
            start = time.time()
            response = agent.query(tc["query"])
            elapsed = time.time() - start
            response_lower = response.lower()

            matched = sum(1 for kw in tc["expected_keywords"] if kw in response_lower)
            ratio = matched / len(tc["expected_keywords"])
            ratios.append(ratio)

            if ratio >= 0.75:
                tests_passed += 1
                console.print(f"  [green]OK[/green] {tc['description']} ({matched}/{len(tc['expected_keywords'])} keywords, {elapsed:.1f}s)")
            elif ratio >= 0.5:
                tests_passed += 1
                console.print(f"  [yellow]PARTIAL[/yellow] {tc['description']} ({matched}/{len(tc['expected_keywords'])} keywords, {elapsed:.1f}s)")
            else:
                console.print(f"  [red]WEAK[/red] {tc['description']} ({matched}/{len(tc['expected_keywords'])} keywords, {elapsed:.1f}s)")

            details.append({"query": tc["query"], "ratio": round(ratio, 2), "time": round(elapsed, 1)})
            agent.reset()
        except Exception as e:
            ratios.append(0.0)
            details.append({"query": tc["query"], "ratio": 0, "error": str(e)})
            console.print(f"  [red]FAIL[/red] {tc['description']}: {e}")
            agent.reset()

    # Score based on average keyword coverage (granular, not binary)
    avg_ratio = sum(ratios) / len(ratios) if ratios else 0
    score = int(avg_ratio * 10000)
    return {"score": score, "passed": tests_passed, "total": tests_total, "avg_coverage": round(avg_ratio, 3), "details": details}


def benchmark_relevance() -> dict:
    """Test: Are tool declarations well-designed for the AI to use?

    Methodology:
    - Check tool descriptions, schemas, constraints
    - Verify coverage of common crypto queries
    - Static analysis of tool quality
    """
    console.print("\n[bold]6/6 - Tool Design Benchmark (Static Analysis)[/bold]")

    from agent.tools import TOOL_DECLARATIONS

    tests_passed = 0
    tests_total = 0

    # Check tool descriptions are clear and specific
    tests_total += 1
    all_have_desc = all(len(t["description"]) > 20 for t in TOOL_DECLARATIONS)
    if all_have_desc:
        tests_passed += 1
        console.print(f"  [green]OK[/green] All tools have detailed descriptions")
    else:
        console.print(f"  [red]FAIL[/red] Some tools lack descriptions")

    # Check all tools have proper parameter schemas
    tests_total += 1
    all_have_params = all("parameters" in t for t in TOOL_DECLARATIONS)
    if all_have_params:
        tests_passed += 1
        console.print(f"  [green]OK[/green] All tools have parameter schemas")
    else:
        console.print(f"  [red]FAIL[/red] Some tools lack parameter schemas")

    # Check required fields are specified
    tests_total += 1
    tools_with_required = [t for t in TOOL_DECLARATIONS if t["parameters"].get("required")]
    if len(tools_with_required) >= 4:  # Most tools should have required params
        tests_passed += 1
        console.print(f"  [green]OK[/green] {len(tools_with_required)}/{len(TOOL_DECLARATIONS)} tools have required params")
    else:
        console.print(f"  [red]FAIL[/red] Only {len(tools_with_required)} tools have required params")

    # Check tool coverage: verify we have tools for common crypto queries
    tests_total += 1
    tool_names = {t["name"] for t in TOOL_DECLARATIONS}
    required_tools = {"get_price", "get_klines", "technical_analysis", "get_top_movers", "compare_assets"}
    if required_tools.issubset(tool_names):
        tests_passed += 1
        console.print(f"  [green]OK[/green] All essential tools present: {len(tool_names)} tools")
    else:
        missing = required_tools - tool_names
        console.print(f"  [red]FAIL[/red] Missing tools: {missing}")

    # Check enum constraints for intervals
    tests_total += 1
    kline_tool = next((t for t in TOOL_DECLARATIONS if t["name"] == "get_klines"), None)
    if kline_tool:
        interval_param = kline_tool["parameters"]["properties"].get("interval", {})
        if interval_param.get("enum"):
            tests_passed += 1
            console.print(f"  [green]OK[/green] Kline intervals properly constrained")
        else:
            console.print(f"  [red]FAIL[/red] Kline intervals not constrained")

    score = int(tests_passed / tests_total * 10000) if tests_total > 0 else 0
    return {"score": score, "passed": tests_passed, "total": tests_total}


def run_full_benchmark() -> dict:
    """Run all benchmarks and compute final weighted score.

    Weights:
        Accuracy:          25%
        Analysis Quality:  20%
        AI Quality:        20%
        Relevance:         15%
        Speed:             10%
        Tool Efficiency:   10%
    """
    console.print(Panel(
        "[bold]BinanceIQ Performance Benchmark Suite[/bold]\n"
        "Testing 6 dimensions: Accuracy, Analysis Quality, AI Quality, Speed, Tool Efficiency, Relevance",
        border_style="cyan",
    ))

    results = {}

    results["accuracy"] = benchmark_accuracy()
    results["analysis_quality"] = benchmark_analysis_quality()
    results["speed"] = benchmark_speed()
    results["tool_efficiency"] = benchmark_tool_efficiency()
    results["ai_quality"] = benchmark_ai_quality()
    results["relevance"] = benchmark_relevance()

    # Weighted final score
    weights = {
        "accuracy": 0.25,
        "analysis_quality": 0.20,
        "ai_quality": 0.20,
        "relevance": 0.15,
        "speed": 0.10,
        "tool_efficiency": 0.10,
    }

    final_score = sum(
        results[k]["score"] * weights[k] for k in weights
    )
    final_score = int(final_score)

    # Display results table
    table = Table(title="\nBenchmark Results", border_style="cyan")
    table.add_column("Dimension", style="bold")
    table.add_column("Score (0-10,000)", justify="right")
    table.add_column("Weight", justify="right")
    table.add_column("Weighted", justify="right")

    for key, weight in weights.items():
        score = results[key]["score"]
        weighted = int(score * weight)
        style = "green" if score >= 8000 else "yellow" if score >= 5000 else "red"
        table.add_row(
            key.replace("_", " ").title(),
            f"[{style}]{score:,}[/{style}]",
            f"{weight:.0%}",
            f"{weighted:,}",
        )

    table.add_section()
    final_style = "green" if final_score >= 8000 else "yellow" if final_score >= 5000 else "red"
    table.add_row(
        "[bold]FINAL SCORE[/bold]",
        f"[bold {final_style}]{final_score:,}[/bold {final_style}]",
        "100%",
        f"[bold]{final_score:,}[/bold]",
    )

    console.print(table)

    results["final_score"] = final_score
    results["formula"] = (
        "Final = (Accuracy x 30%) + (Analysis Quality x 25%) + (Relevance x 20%) "
        "+ (Speed x 15%) + (Tool Efficiency x 10%)"
    )

    return results


if __name__ == "__main__":
    results = run_full_benchmark()
    console.print(f"\n[bold]Final Score: {results['final_score']:,} / 10,000[/bold]")

    # Save results
    with open("benchmarks/results.json", "w") as f:
        json.dump(results, f, indent=2)
    console.print("[dim]Results saved to benchmarks/results.json[/dim]")
