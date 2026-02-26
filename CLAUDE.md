# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Multi-index stock screener for CAC40, DAX40, and NASDAQ100 (~183 stocks total). Fetches 1-year EOD data from Marketstack API, computes technical indicators, generates investment scores, and serves results via a Flask web UI.

## Commands

```bash
# Run the web interface (port 5001)
python app.py

# Run CLI diagnostic tests (6 tests, colored output)
python3 cli_test.py

# Run batch test of all 183 stocks
python full_test.py
```

## Architecture

**`app.py`** — Flask backend (port 5001). Core scoring engine + API routes + SQLite persistence.

**`templates/index.html`** — Single-page vanilla JS frontend. Polls `/api/refresh/status` during refresh, displays tabbed stock tables with signal modals.

**`screener.db`** — SQLite database, `stocks` table keyed on `(idx, ticker)`.

**`cli_test.py`** — Connectivity, ticker validation, scoring smoke tests.

**`full_test.py`** — Batch fetch of all tickers in groups of 10.

## Data Flow

```
fetch_one(idx, ticker)
  → Marketstack v1 /eod (1 year EOD data)
  → compute_score(closes, volumes)
      → EMA(20, 50, 200), RSI(14), MACD, Bollinger Bands
      → 7 signals → score = (bulls - bears) / total * 100
      → STRONG BUY (≥60) / BUY (≥20) / NEUTRAL / SELL (≤-20) / STRONG SELL (≤-60)
  → yfinance (market cap)
  → upsert to screener.db
```

Refresh runs in a background thread (`_refresh_lock` prevents concurrent runs, `_refresh_state` tracks progress).

## API Routes

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Serve index.html |
| `/api/stocks/<idx>` | GET | All stocks for index, sorted by score |
| `/api/refresh/<idx>` | POST | Trigger full refresh (background) |
| `/api/refresh/status` | GET | Progress of running refresh |
| `/api/refresh/<idx>/retry` | POST | Re-fetch only failed stocks |
| `/api/indices` | GET | All indices with counts and status |
| `/api/test/<ticker>` | GET | Debug single ticker |

## Key Config (hardcoded in app.py)

```python
API_KEY = "33ad37dc8c2944d7bec281e7c9a378ab"  # Marketstack
BASE_V1 = "http://api.marketstack.com/v1"
DELAY   = 0.5  # seconds between API calls
DB_PATH = Path(__file__).parent / "screener.db"
```

## Ticker Format

- European: `SYMBOL.EXCHANGE` (e.g., `MC.XPAR` for LVMH, `ADS.XFRA` for Adidas)
- US: bare symbol (e.g., `AAPL`, `NVDA`)

**yfinance conversion** (in `to_yf_ticker()`): `.XPAR→.PA`, `.XFRA/.XETR→.DE`, `.XAMS→.AS`, etc.

## Indicators

All indicators are implemented in pure Python (no numpy/pandas). Failed fetches are stored in DB with an `error` field so they can be retried individually.
