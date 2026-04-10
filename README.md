# BinanceIQ — AI Crypto Intelligence Agent

> Real-time cryptocurrency market intelligence powered by Groq (Llama 3.3 70B) + Binance public API.

**Ask questions in plain English. Get data-backed crypto analysis instantly.**

```
You: "How's BTC doing today?"
BinanceIQ: BTC is at $67,420, down 2.3% in 24h. RSI is 38 (approaching oversold).
           MACD shows bearish crossover but volume is declining — selling pressure
           is weakening. Risk level: MODERATE.
```

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Groq](https://img.shields.io/badge/AI-Llama%203.3%2070B%20via%20Groq-orange)
![Binance](https://img.shields.io/badge/Data-Binance%20API-yellow)
![Cursor](https://img.shields.io/badge/IDE-Cursor%20Ready-purple)

---

## What It Does

BinanceIQ is a **tool-using AI agent** that connects to Binance's live market data and provides crypto intelligence through natural language conversation.

Unlike simple chatbots that just generate text, BinanceIQ **decides which tools to call**, fetches real data, computes real indicators, and synthesizes actionable analysis.

### Capabilities

| Feature | Description |
|---------|-------------|
| **Real-time Prices** | Live price, 24h change, volume, high/low for any coin on Binance |
| **Technical Analysis** | RSI, MACD, Bollinger Bands, SMA, EMA, ATR, OBV with interpretations |
| **Market Scanner** | Top gainers/losers filtered by volume (>$1M daily) |
| **Order Book** | Bid/ask depth analysis for supply/demand insights |
| **Asset Comparison** | Side-by-side analysis of multiple coins |
| **Sentiment Scoring** | Multi-indicator sentiment aggregation (0-100 scale) |

### Example Queries

```
"Run technical analysis on ETH with 4-hour candles"
"What are the top movers right now?"
"Compare BTC, ETH, and SOL"
"Is SOL overbought or oversold?"
"Show me the BTC order book"
"What's the RSI and MACD for BNB?"
```

---

## Architecture

```
┌─────────────────────────────────────┐
│  Web UI (FastAPI)  │  CLI (Rich)    │  ← Dual interface
├─────────────────────────────────────┤
│   Groq AI Brain (Llama 3.3 70B)    │  ← Tool-use agent (function-calling)
│   Decides WHAT to fetch & HOW      │     Chains multiple tools per query
├─────────────────────────────────────┤
│   Tool Layer                        │
│  ┌──────────────┐ ┌──────────────┐  │
│  │ Binance API  │ │  Technical   │  │  ← Real APIs, real calculations
│  │ (Public)     │ │  Analysis    │  │
│  └──────────────┘ └──────────────┘  │
└─────────────────────────────────────┘
```

**How it works:**
1. You ask a question in natural language
2. The AI decides which tools to call (may chain multiple)
3. Tools fetch live Binance data and compute indicators
4. The AI synthesizes everything into a clear, actionable response

### Tech Stack

- **Groq (Llama 3.3 70B Versatile)** — AI reasoning with function-calling (free tier)
- **Binance Public REST API** — Real-time market data (no auth needed)
- **pandas + ta** — Technical analysis computations
- **FastAPI + Uvicorn** — Minimalistic web UI
- **Rich** — Terminal UI (CLI mode)
- **python-dotenv** — Secure configuration management

### Provider Abstraction

The agent is designed with swappable AI providers. While it ships with Groq/Llama (free), switching to Claude or GPT requires only changing the model configuration in `agent/core.py`. The tool layer is provider-agnostic.

---

## Quick Start

### Prerequisites

- Python 3.11+
- A free Groq API key ([get one here](https://console.groq.com/keys))

### Setup

```bash
# Clone the repository
git clone https://github.com/SahanaMathew/Binance_AI_Agent.git
cd Binance_AI_Agent

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# or: .venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and add your GROQ_API_KEY

# Run the web UI (default)
python main.py

# Or run the CLI
python main.py --cli

# Custom port
python main.py --port 3000
```

### Cursor Setup

This project is fully Cursor-configured:
- `.cursorrules` contains complete project context, conventions, and architecture
- Open the project in Cursor and the AI assistant will understand the entire codebase
- Use Cursor's multi-agent feature to extend the agent's capabilities

---

## Project Structure

```
binanceiq/
├── .cursorrules          # Cursor IDE configuration
├── .env.example          # Environment template (no secrets)
├── .gitignore            # Git ignore rules
├── requirements.txt      # Python dependencies
├── main.py               # Entry point (web or --cli)
├── agent/
│   ├── __init__.py
│   ├── core.py           # Groq/Llama agent orchestrator (tool-use loop)
│   ├── binance_client.py # Binance public API wrapper
│   ├── analyzer.py       # Technical analysis engine
│   ├── tools.py          # Tool declarations + executor
│   ├── prompts.py        # System prompt / persona
│   └── cli.py            # Rich terminal interface
├── web/
│   ├── app.py            # FastAPI server
│   └── static/
│       └── index.html    # Responsive chat UI
├── benchmarks/
│   ├── benchmark.py      # Performance evaluation suite
│   └── results.json      # Latest benchmark results
└── tests/
    └── test_agent.py     # Test suite
```

---

## Performance Metrics

### Scoring System (1–10,000 scale)

The agent is evaluated on **6 dimensions** with a transparent weighted formula:

```
Final Score = (Accuracy × 25%) + (Analysis Quality × 20%) + (AI Quality × 20%)
            + (Relevance × 15%) + (Speed × 10%) + (Tool Efficiency × 10%)
```

| Dimension | Weight | What It Measures |
|-----------|--------|------------------|
| **Accuracy** | 25% | Data correctness: field presence, numeric validity, price within 24h range, kline continuity |
| **Analysis Quality** | 20% | TA correctness: RSI range (0-100), Bollinger ordering, SMA within price range, MACD completeness |
| **AI Quality** | 20% | Full pipeline test: sends real queries to agent, checks keyword coverage in responses (granular 0-100% scoring) |
| **Relevance** | 15% | Tool design quality: descriptions, schemas, constraints, coverage of common queries |
| **Speed** | 10% | Response time: <1s = 10K, <2s = 8K, <3s = 6K, <5s = 4K, >5s = 2K |
| **Tool Efficiency** | 10% | Edge case handling: symbol normalization, invalid inputs, empty data, interval support |

### Latest Score: **8,800 / 10,000**

| Dimension | Score |
|-----------|-------|
| Accuracy | 10,000 |
| Analysis Quality | 10,000 |
| AI Quality | 4,000 (rate-limited on free tier) |
| Relevance | 10,000 |
| Speed | 10,000 |
| Tool Efficiency | 10,000 |

**Note on honesty**: The data layer (Accuracy, Analysis, Speed, Tool Efficiency) scores perfectly because these are deterministic — our code either returns correct data or it doesn't. The AI Quality dimension tests the full Groq pipeline and is non-deterministic — it varies based on LLM response quality and rate limits. On free tier, rate limits can reduce the score. With a paid tier or different provider, AI Quality would likely score 8,000-10,000.

### Running Benchmarks

```bash
python -m benchmarks.benchmark
```

This outputs a detailed report with per-test results and a final weighted score.

---

## Benchmark: BinanceIQ vs Default Cursor Claude

| Dimension | Default Cursor Claude | BinanceIQ Agent | Winner |
|-----------|----------------------|-----------------|--------|
| **Real-time data** | ❌ No live market data (training cutoff) | ✅ Live Binance API data | BinanceIQ |
| **Technical analysis** | ⚠️ Can explain concepts, cannot compute live indicators | ✅ Computes RSI, MACD, Bollinger, SMA, EMA, ATR, OBV on live data | BinanceIQ |
| **Market scanning** | ❌ Cannot scan current market | ✅ Top gainers/losers with volume filter | BinanceIQ |
| **Asset comparison** | ⚠️ Can compare from memory (outdated) | ✅ Real-time side-by-side with live TA | BinanceIQ |
| **Order book** | ❌ No access | ✅ Live bid/ask depth | BinanceIQ |
| **Accuracy** | ❌ Hallucinates prices | ✅ Real data, verified in benchmarks | BinanceIQ |
| **General knowledge** | ✅ Broad crypto knowledge | ⚠️ Focused on data analysis | Cursor |
| **Code assistance** | ✅ Full IDE integration | ❌ Not a code assistant | Cursor |

### Key Insight

Default Cursor Claude is a **general-purpose code assistant** that knows about crypto conceptually but has **zero access to live data**. It will hallucinate prices and cannot compute real indicators.

BinanceIQ is a **specialized tool-using agent** that trades breadth for depth — it has live market access, real computations, and data-backed analysis. For crypto market intelligence, it is categorically superior.

**They serve different purposes and are complementary, not competing.**

---

## Problem Specialization

### The Problem

**Crypto traders and teams need fast, contextual market analysis, but the current workflow is fragmented:**

1. Check prices on one tab
2. Open TradingView for charts
3. Switch to another tool for indicators
4. Read news on yet another platform
5. Try to synthesize all of this mentally

This context-switching is slow, error-prone, and doesn't scale.

### Why This Problem?

**Three reasons this was my #1 priority:**

1. **Direct alignment with Must Company's priorities** — The job posting explicitly states Binance integration is a high-priority project. Building an agent that solves a real Binance-related problem demonstrates priority definition ability — the #1 quality they're hiring for.

2. **Real, unsolved problem** — While there are charting tools and bots, there is no good conversational interface that combines live data + technical analysis + AI reasoning. The natural language interface is genuinely useful, not just a demo.

3. **FDE-appropriate scope** — This is the kind of problem an FDE solves: messy, cross-system, needs to work now. Not a 6-month research project — a deployable solution built with AI-first tools in days.

### Why Not Something Else?

- ❌ **Another chatbot** — Must Company already has one (HR bot). No differentiation.
- ❌ **Task management tool** — Too abstract, hard to demo impact.
- ❌ **Code review agent** — Doesn't align with their stated Binance priority.
- ✅ **Binance intelligence** — Directly useful, immediately impressive, aligned with business.

---

## Design Decisions

1. **Groq free tier instead of paid API** — Practical choice. Shows engineering judgment: the agent works without cost barriers. Swappable to Claude with one config change.

2. **Public Binance API only** — No auth tokens, no trading, no secrets. Anyone can clone and run this. Security by design.

3. **Tool-use over prompt engineering** — The agent calls structured tools, not just generating text. This is how production agents are built.

4. **Dual interface: Web UI + CLI** — A minimalist, mobile-responsive web chat interface for easy demos, plus a Rich terminal CLI for power users. Both share the same agent core.

5. **Comprehensive benchmarks** — Transparent scoring with reproducible tests. Not self-reported, not subjective.

---

## Security

- ✅ No API keys in code — all secrets via `.env`
- ✅ `.env` is in `.gitignore`
- ✅ `.env.example` provided as template
- ✅ Binance public API only — no auth, no trading capability
- ✅ No credentials, tokens, or sensitive data in repository

---

## Disclaimer

This agent provides market data analysis and is **NOT financial advice**. Cryptocurrency trading involves significant risk. Always do your own research (DYOR) before making investment decisions.

---

## License

MIT

---

*Built as a quest submission for Must Company FDE position.*
*AI-first development using Cursor + Claude Code.*
