# Stock Screener — CAC40 · DAX40 · NASDAQ100

A technical analysis screener for European and US equity indices. Fetches 1-year of historical data, computes indicators, scores each stock, and serves the results through a web interface.

## Features

- **3 indices**: CAC40 (42 stocks), DAX40 (41 stocks), NASDAQ100 (100 stocks)
- **Technical indicators**: EMA (20/50/200), RSI (14), MACD, Bollinger Bands, Golden/Death Cross
- **Scoring**: Each stock gets a score from −100 to +100 based on bullish vs bearish signals
- **Recommendations**: STRONG BUY / BUY / NEUTRAL / SELL / STRONG SELL
- **Market cap**: Fetched via yfinance
- **Persistent storage**: SQLite database with per-stock error tracking and retry support
- **Live refresh**: Background threading with real-time progress bar in the UI

## Stack

- **Backend**: Python / Flask
- **Data sources**: [Marketstack API](https://marketstack.com) (EOD data) + yfinance (market cap)
- **Database**: SQLite (`screener.db`)
- **Frontend**: Vanilla JS, single-page, no framework

## Getting Started

### Prerequisites

```bash
pip install flask requests yfinance
```

### Run

```bash
python app.py
# Open http://localhost:5001
```

Click **REFRESH** on any index tab to fetch and score all stocks.

## Scoring Logic

Each stock is evaluated against 7 signals:

| Signal | Bullish condition | Bearish condition |
|--------|------------------|------------------|
| RSI | < 30 (oversold) | > 70 (overbought) |
| MACD | Crosses above signal | Crosses below signal |
| Price vs EMA20 | Above | Below |
| Price vs EMA50 | Above | Below |
| Price vs EMA200 | Above | Below |
| Bollinger Bands | Near lower band | Near upper band |
| Golden/Death Cross | EMA50 > EMA200 | EMA50 < EMA200 |

```
score = (bullish_signals - bearish_signals) / total_signals × 100
```

| Score | Recommendation |
|-------|---------------|
| ≥ 60 | STRONG BUY |
| ≥ 20 | BUY |
| ≤ −20 | SELL |
| ≤ −60 | STRONG SELL |
| else | NEUTRAL |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/stocks/<idx>` | GET | All stocks for an index, sorted by score |
| `/api/refresh/<idx>` | POST | Trigger full refresh (runs in background) |
| `/api/refresh/status` | GET | Current refresh progress |
| `/api/refresh/<idx>/retry` | POST | Re-fetch only stocks with errors |
| `/api/indices` | GET | All indices with counts and last update |
| `/api/test/<ticker>` | GET | Debug a single ticker |

## Testing

```bash
# CLI diagnostic tests (connectivity, scoring, DB state)
python3 cli_test.py

# Batch test all ~183 stocks
python full_test.py
```

## Ticker Format

- **European**: `SYMBOL.EXCHANGE` — e.g., `MC.XPAR` (LVMH Paris), `ADS.XFRA` (Adidas Frankfurt)
- **US**: bare symbol — e.g., `AAPL`, `NVDA`

All indicators are implemented in pure Python without numpy or pandas.
