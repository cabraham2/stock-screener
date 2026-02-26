<div align="center">
  <img src="images/icon.svg" width="90" alt="Stock Screener icon"/>
  <h1>Stock Screener</h1>
  <p><strong>Quantitative technical analysis screener for CAC40, DAX40 and NASDAQ100</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python"/>
    <img src="https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white" alt="Flask"/>
    <img src="https://img.shields.io/badge/License-MIT-22c55e" alt="MIT License"/>
    <img src="https://img.shields.io/badge/PRs-welcome-3b82f6" alt="PRs welcome"/>
  </p>
</div>

---

## Why I built this

I follow European and US equity markets daily as part of my trading activity. The problem: manually checking dozens of stocks one by one to decide which ones deserve attention is slow and inconsistent. I wanted a tool that would give me a **clear, reproducible quantitative signal** for each stock in the major indices — something I could refresh in the morning and instantly see which names are trending bullish or bearish based on real technical indicators.

So I built this screener on top of [Marketstack](https://marketstack.com) for historical data and [yfinance](https://pypi.org/project/yfinance/) for market cap. It scores every stock from −100 to +100 using a combination of classic indicators, displays everything in a clean web interface, and lets me drill into the detail signals for any stock in one click.

## Screenshots

<div align="center">
  <img src="images/screenshot-cac40-strong-buy.png" width="700" alt="CAC40 — Strong Buy stocks"/>
  <p><em>CAC40 tab — stocks sorted by quantitative score, top STRONG BUY names highlighted</em></p>
</div>

<div align="center">
  <img src="images/screenshot-nasdaq-strong-sell.png" width="700" alt="NASDAQ — Strong Sell stocks"/>
  <p><em>NASDAQ tab — bearish session, most stocks in STRONG SELL territory</em></p>
</div>

<div align="center">
  <img src="images/screenshot-signals-detail.png" width="400" alt="Signal detail modal"/>
  <p><em>Detail modal — full signal breakdown for a single stock (Safran, +71.4 STRONG BUY)</em></p>
</div>

## Features

- **3 major indices** — CAC40, DAX40, NASDAQ100
- **7 technical signals** per stock: EMA 20/50/200, RSI, MACD, Bollinger Bands, Golden/Death Cross
- **Score −100 → +100** combining bullish vs bearish signals
- **5 recommendation levels** — STRONG BUY / BUY / NEUTRAL / SELL / STRONG SELL
- **Market cap** pulled from yfinance
- **Detail modal** — full signal breakdown with values and direction for any stock
- **Background refresh** with live progress bar — non-blocking, retry failed stocks individually
- **Persistent SQLite cache** — no re-fetch needed between sessions

## Scoring logic

Each stock is evaluated against 7 independent signals:

| Signal | Bullish | Bearish |
|--------|---------|---------|
| RSI (14) | < 30 — oversold | > 70 — overbought |
| MACD | Crosses above signal line | Crosses below signal line |
| Price vs EMA20 | Above | Below |
| Price vs EMA50 | Above | Below |
| Price vs EMA200 | Above | Below |
| Bollinger Bands | Near lower band | Near upper band |
| Golden / Death Cross | EMA50 > EMA200 | EMA50 < EMA200 |

```
score = (bullish_signals − bearish_signals) / total_signals × 100
```

| Score | Recommendation |
|-------|---------------|
| ≥ 60  | ✅ STRONG BUY  |
| ≥ 20  | 🟢 BUY         |
| > −20 | ⚪ NEUTRAL     |
| ≤ −20 | 🔴 SELL        |
| ≤ −60 | ❌ STRONG SELL |

All indicators are implemented in **pure Python** — no numpy or pandas dependency.

## Getting started

### 1. Clone and install

```bash
git clone https://github.com/cabraham2/stock-screener.git
cd stock-screener
pip install flask requests yfinance python-dotenv
```

### 2. Configure your API key

Create a `.env` file at the root:

```bash
MARKETSTACK_API_KEY=your_api_key_here
```

Get a free API key at [marketstack.com](https://marketstack.com) (1,000 calls/month on free tier).

### 3. Run

```bash
python app.py
# → http://localhost:5001
```

Click **Rafraîchir** on any index tab to fetch and score all stocks. Results are cached in `screener.db` and survive restarts.

## API reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/stocks/<idx>` | GET | All stocks for an index, sorted by score |
| `/api/refresh/<idx>` | POST | Trigger full refresh (background thread) |
| `/api/refresh/status` | GET | Live refresh progress |
| `/api/refresh/<idx>/retry` | POST | Re-fetch only failed stocks |
| `/api/indices` | GET | All indices with counts and last update |
| `/api/test/<ticker>` | GET | Debug a single ticker |

`<idx>` is one of: `cac40`, `dax40`, `nasdaq100`

## Testing

```bash
# CLI diagnostic — connectivity, scoring, DB state
python3 cli_test.py

# Batch test all tickers
python full_test.py
```

## Ticker format

- **European**: `SYMBOL.EXCHANGE` — e.g. `MC.XPAR` (LVMH Paris), `SAP.XFRA` (SAP Frankfurt)
- **US**: bare symbol — e.g. `AAPL`, `NVDA`

## Contributing

Contributions are welcome — whether it's adding missing tickers, new indicators, UI improvements, or better error handling.

1. Fork the repo
2. Create a branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'feat: add my feature'`
4. Push and open a Pull Request

If you find a bug or have a suggestion, feel free to [open an issue](https://github.com/cabraham2/stock-screener/issues).

## License

MIT — see [LICENSE](LICENSE) for details.
