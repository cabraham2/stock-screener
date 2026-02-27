"""
Screener multi-indice — CAC40 / DAX40 / NASDAQ100
Flask backend + SQLite cache + scoring quant
Usage: python app.py  → http://localhost:5001
"""

import json
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import os

import requests
import yfinance as yf
from dotenv import load_dotenv
from flask import Flask, jsonify, make_response, render_template, request

load_dotenv()

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
API_KEY  = os.getenv("MARKETSTACK_API_KEY")
BASE_V1  = "http://api.marketstack.com/v1"    # v1 = supports all exchanges (XPAR, XFRA...) on free tier
BASE_V2  = "https://api.marketstack.com/v2"  # v2 = US stocks only on free tier
DB_PATH  = Path(__file__).parent / "screener.db"
SCORING_SETTINGS_PATH = Path(__file__).parent / "scoring_settings.json"
DELAY    = 0.5  # seconds between API calls

# ─────────────────────────────────────────
# TICKER LISTS
# ─────────────────────────────────────────
CAC40 = [
    ("AI.XPAR",   "Air Liquide"),
    ("AIR.XPAR",  "Airbus"),
    ("ALO.XPAR",  "Alstom"),
    ("ACA.XPAR",  "Crédit Agricole"),
    ("BN.XPAR",   "Danone"),
    ("BNP.XPAR",  "BNP Paribas"),
    ("CA.XPAR",   "Carrefour"),
    ("CAP.XPAR",  "Capgemini"),
    ("CS.XPAR",   "AXA"),
    ("DSY.XPAR",  "Dassault Systèmes"),
    ("EDEN.XPAR", "Edenred"),
    ("EL.XPAR",   "EssilorLuxottica"),
    ("ENGI.XPAR", "Engie"),
    ("ERF.XPAR",  "Eurofins Scientific"),
    ("GLE.XPAR",  "Société Générale"),
    ("HO.XPAR",   "Thales"),
    ("KER.XPAR",  "Kering"),
    ("HOLN.XSWX", "Holcim"),
    ("LR.XPAR",   "Legrand"),
    ("MC.XPAR",   "LVMH"),
    ("ML.XPAR",   "Michelin"),
    ("MT.XAMS",   "ArcelorMittal"),
    ("OR.XPAR",   "L'Oréal"),
    ("ORA.XPAR",  "Orange"),
    ("PUB.XPAR",  "Publicis"),
    ("RI.XPAR",   "Pernod Ricard"),
    ("RMS.XPAR",  "Hermès"),
    ("RNO.XPAR",  "Renault"),
    ("SAF.XPAR",  "Safran"),
    ("SAN.XPAR",  "Sanofi"),
    ("SGO.XPAR",  "Saint-Gobain"),
    ("STMPA.XPAR","STMicroelectronics"),
    ("SU.XPAR",   "Schneider Electric"),
    ("TEP.XPAR",  "Teleperformance"),
    ("TTE.XPAR",  "TotalEnergies"),
    ("URW.XPAR",  "Unibail-Rodamco-Westfield"),
    ("VIE.XPAR",  "Veolia"),
    ("VIV.XPAR",  "Vivendi"),
    ("DG.XPAR",   "Vinci"),
    ("EN.XPAR",   "Bouygues"),
]

DAX40 = [
    ("ADS.XFRA",  "Adidas"),
    ("AIR.XFRA",  "Airbus"),
    ("ALV.XFRA",  "Allianz"),
    ("BAS.XFRA",  "BASF"),
    ("BAYN.XFRA", "Bayer"),
    ("BEI.XFRA",  "Beiersdorf"),
    ("BMW.XFRA",  "BMW"),
    ("BNR.XFRA",  "Brenntag"),
    ("CBK.XFRA",  "Commerzbank"),
    ("CON.XFRA",  "Continental"),
    ("DB1.XFRA",  "Deutsche Börse"),
    ("DBK.XFRA",  "Deutsche Bank"),
    ("DHL.XFRA",  "DHL Group"),
    ("DTG.XFRA",  "Daimler Truck"),
    ("DTE.XFRA",  "Deutsche Telekom"),
    ("EOAN.XFRA", "E.ON"),
    ("FRE.XFRA",  "Fresenius"),
    ("HEI.XFRA",  "Heidelberg Materials"),
    ("HEN3.XFRA", "Henkel"),
    ("HNR1.XFRA", "Hannover Rück"),
    ("IFX.XFRA",  "Infineon"),
    ("MBG.XFRA",  "Mercedes-Benz"),
    ("MRK.XFRA",  "Merck KGaA"),
    ("MTX.XFRA",  "MTU Aero Engines"),
    ("MUV2.XFRA", "Munich Re"),
    ("PAG.XFRA",  "Porsche AG"),
    ("PAH3.XFRA", "Porsche SE"),
    ("QIA.XFRA",  "QIAGEN"),
    ("RWE.XFRA",  "RWE"),
    ("SAP.XFRA",  "SAP"),
    ("SRT.XFRA",  "Sartorius"),
    ("SIE.XFRA",  "Siemens"),
    ("ENR.XFRA",  "Siemens Energy"),
    ("SHL.XFRA",  "Siemens Healthineers"),
    ("SY1.XFRA",  "Symrise"),
    ("VNA.XFRA",  "Vonovia"),
    ("VOW3.XFRA", "Volkswagen"),
    ("ZAL.XFRA",  "Zalando"),
    ("1COV.XFRA", "Covestro"),
    ("FME.XFRA",  "Fresenius Medical Care"),
]

NASDAQ100 = [
    ("AAPL",  "Apple"),
    ("MSFT",  "Microsoft"),
    ("NVDA",  "NVIDIA"),
    ("AMZN",  "Amazon"),
    ("META",  "Meta Platforms"),
    ("GOOGL", "Alphabet A"),
    ("GOOG",  "Alphabet C"),
    ("TSLA",  "Tesla"),
    ("AVGO",  "Broadcom"),
    ("COST",  "Costco"),
    ("NFLX",  "Netflix"),
    ("ASML",  "ASML Holding"),
    ("AZN",   "AstraZeneca"),
    ("TMUS",  "T-Mobile US"),
    ("AMD",   "Advanced Micro Devices"),
    ("PEP",   "PepsiCo"),
    ("LIN",   "Linde"),
    ("CSCO",  "Cisco"),
    ("ADBE",  "Adobe"),
    ("TXN",   "Texas Instruments"),
    ("QCOM",  "Qualcomm"),
    ("AMGN",  "Amgen"),
    ("INTU",  "Intuit"),
    ("ISRG",  "Intuitive Surgical"),
    ("BKNG",  "Booking Holdings"),
    ("AMAT",  "Applied Materials"),
    ("MU",    "Micron Technology"),
    ("HON",   "Honeywell"),
    ("LRCX",  "Lam Research"),
    ("ADI",   "Analog Devices"),
    ("PANW",  "Palo Alto Networks"),
    ("SBUX",  "Starbucks"),
    ("GILD",  "Gilead Sciences"),
    ("MELI",  "MercadoLibre"),
    ("MDLZ",  "Mondelez International"),
    ("ADP",   "Automatic Data Processing"),
    ("CRWD",  "CrowdStrike"),
    ("KLAC",  "KLA Corporation"),
    ("SNPS",  "Synopsys"),
    ("CDNS",  "Cadence Design"),
    ("REGN",  "Regeneron"),
    ("CTAS",  "Cintas"),
    ("ABNB",  "Airbnb"),
    ("CSX",   "CSX Corporation"),
    ("ORLY",  "O'Reilly Automotive"),
    ("NXPI",  "NXP Semiconductors"),
    ("WDAY",  "Workday"),
    ("FTNT",  "Fortinet"),
    ("MRVL",  "Marvell Technology"),
    ("KDP",   "Keurig Dr Pepper"),
    ("PAYX",  "Paychex"),
    ("FAST",  "Fastenal"),
    ("DXCM",  "DexCom"),
    ("MNST",  "Monster Beverage"),
    ("ROST",  "Ross Stores"),
    ("ODFL",  "Old Dominion Freight"),
    ("IDXX",  "IDEXX Laboratories"),
    ("VRSK",  "Verisk Analytics"),
    ("CPRT",  "Copart"),
    ("TEAM",  "Atlassian"),
    ("ZS",    "Zscaler"),
    ("EA",    "Electronic Arts"),
    ("GEHC",  "GE Healthcare"),
    ("ON",    "ON Semiconductor"),
    ("DDOG",  "Datadog"),
    ("FANG",  "Diamondback Energy"),
    ("XEL",   "Xcel Energy"),
    ("CSGP",  "CoStar Group"),
    ("ANSS",  "Ansys"),
    ("BIIB",  "Biogen"),
    ("DLTR",  "Dollar Tree"),
    ("TTD",   "The Trade Desk"),
    ("ILMN",  "Illumina"),
    ("ALGN",  "Align Technology"),
    ("ENPH",  "Enphase Energy"),
    ("SIRI",  "Sirius XM"),
    ("PLTR",  "Palantir"),
    ("OKTA",  "Okta"),
    ("RIVN",  "Rivian"),
    ("LCID",  "Lucid Group"),
    ("WBD",   "Warner Bros Discovery"),
    ("MRNA",  "Moderna"),
    ("ARM",   "Arm Holdings"),
]

INDICES = {
    "cac40":    {"label": "CAC 40",    "tickers": CAC40,    "flag": "🇫🇷"},
    "dax40":    {"label": "DAX 40",    "tickers": DAX40,    "flag": "🇩🇪"},
    "nasdaq100":{"label": "NASDAQ 100","tickers": NASDAQ100,"flag": "🇺🇸"},
}

SCORING_PROFILES = {
    "balanced": {
        "weights": {
            "rsi": 1.0, "macd": 1.0, "ema20": 1.0, "ema50": 1.0,
            "ema200": 1.0, "bollinger": 1.0, "cross": 1.0,
        },
        "thresholds": {
            "strong_buy": 60.0, "buy": 20.0, "sell": -20.0, "strong_sell": -60.0,
        },
    },
    "trend_following": {
        "weights": {
            "rsi": 0.6, "macd": 1.2, "ema20": 1.3, "ema50": 1.4,
            "ema200": 1.6, "bollinger": 0.4, "cross": 1.8,
        },
        "thresholds": {
            "strong_buy": 55.0, "buy": 15.0, "sell": -15.0, "strong_sell": -55.0,
        },
    },
    "mean_reversion": {
        "weights": {
            "rsi": 1.8, "macd": 0.8, "ema20": 0.7, "ema50": 0.7,
            "ema200": 0.6, "bollinger": 1.8, "cross": 0.5,
        },
        "thresholds": {
            "strong_buy": 50.0, "buy": 18.0, "sell": -18.0, "strong_sell": -50.0,
        },
    },
}

DEFAULT_SCORING_SETTINGS = {
    "profile": "balanced",
    "weights": SCORING_PROFILES["balanced"]["weights"],
    "thresholds": SCORING_PROFILES["balanced"]["thresholds"],
    "rsi": {"oversold": 30.0, "overbought": 70.0},
    "include_neutral_in_total": True,
}

# ─────────────────────────────────────────
# FLASK
# ─────────────────────────────────────────
app = Flask(__name__)


def _json_clone(obj: Any) -> Any:
    return json.loads(json.dumps(obj))


def _merge_dict(base: dict, updates: dict) -> dict:
    out = _json_clone(base)
    for k, v in updates.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge_dict(out[k], v)
        else:
            out[k] = v
    return out


def _as_float(value: Any, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _as_int(value: Any, fallback: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def validate_scoring_settings(raw: dict) -> dict:
    settings = _merge_dict(DEFAULT_SCORING_SETTINGS, raw or {})

    profile = settings.get("profile")
    if profile not in SCORING_PROFILES:
        profile = "balanced"
    settings["profile"] = profile

    default_weights = SCORING_PROFILES[profile]["weights"]
    merged_weights = _merge_dict(default_weights, settings.get("weights", {}))
    weights = {}
    for key, default_val in default_weights.items():
        weights[key] = max(0.0, min(5.0, _as_float(merged_weights.get(key), default_val)))
    settings["weights"] = weights

    default_thr = SCORING_PROFILES[profile]["thresholds"]
    merged_thr = _merge_dict(default_thr, settings.get("thresholds", {}))
    thresholds = {
        "strong_buy": _as_float(merged_thr.get("strong_buy"), default_thr["strong_buy"]),
        "buy": _as_float(merged_thr.get("buy"), default_thr["buy"]),
        "sell": _as_float(merged_thr.get("sell"), default_thr["sell"]),
        "strong_sell": _as_float(merged_thr.get("strong_sell"), default_thr["strong_sell"]),
    }
    thresholds["strong_buy"] = max(thresholds["strong_buy"], thresholds["buy"])
    thresholds["strong_sell"] = min(thresholds["strong_sell"], thresholds["sell"])
    thresholds["buy"] = min(thresholds["buy"], thresholds["strong_buy"])
    thresholds["sell"] = max(thresholds["sell"], thresholds["strong_sell"])
    settings["thresholds"] = thresholds

    rsi_cfg = _merge_dict(DEFAULT_SCORING_SETTINGS["rsi"], settings.get("rsi", {}))
    oversold = max(1.0, min(49.0, _as_float(rsi_cfg.get("oversold"), 30.0)))
    overbought = max(51.0, min(99.0, _as_float(rsi_cfg.get("overbought"), 70.0)))
    if overbought <= oversold:
        overbought = min(99.0, oversold + 10.0)
    settings["rsi"] = {"oversold": oversold, "overbought": overbought}

    settings["include_neutral_in_total"] = bool(settings.get("include_neutral_in_total", True))
    return settings


def load_scoring_settings() -> dict:
    if SCORING_SETTINGS_PATH.exists():
        try:
            return validate_scoring_settings(json.loads(SCORING_SETTINGS_PATH.read_text()))
        except Exception as e:
            print(f"  scoring settings load error: {e}")
    return validate_scoring_settings(_json_clone(DEFAULT_SCORING_SETTINGS))


def save_scoring_settings(settings: dict) -> None:
    SCORING_SETTINGS_PATH.write_text(json.dumps(settings, indent=2))


SCORING_SETTINGS = load_scoring_settings()

# ─────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────
def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS stocks (
                idx         TEXT NOT NULL,
                ticker      TEXT NOT NULL,
                name        TEXT,
                price       REAL,
                currency    TEXT,
                market_cap  TEXT,
                volume      REAL,
                week_chg    REAL,
                score       REAL,
                reco        TEXT,
                bulls       INTEGER,
                bears       INTEGER,
                signals     TEXT,
                updated_at  TEXT,
                error       TEXT,
                PRIMARY KEY (idx, ticker)
            )
        """)
        con.commit()


def upsert(idx: str, row: dict):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            INSERT INTO stocks
                (idx,ticker,name,price,currency,market_cap,volume,week_chg,score,reco,bulls,bears,signals,updated_at,error)
            VALUES
                (:idx,:ticker,:name,:price,:currency,:market_cap,:volume,:week_chg,:score,:reco,:bulls,:bears,:signals,:updated_at,:error)
            ON CONFLICT(idx,ticker) DO UPDATE SET
                name=excluded.name, price=excluded.price, currency=excluded.currency,
                market_cap=excluded.market_cap, volume=excluded.volume,
                week_chg=excluded.week_chg, score=excluded.score,
                reco=excluded.reco, bulls=excluded.bulls, bears=excluded.bears,
                signals=excluded.signals, updated_at=excluded.updated_at, error=excluded.error
        """, row)
        con.commit()


def get_stocks(idx: str) -> list[dict]:
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT * FROM stocks WHERE idx=? ORDER BY score DESC NULLS LAST",
            (idx,)
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        if d.get("signals"):
            try:
                d["signals"] = json.loads(d["signals"])
            except Exception:
                d["signals"] = []
        result.append(d)
    return result


def has_data(idx: str) -> bool:
    with sqlite3.connect(DB_PATH) as con:
        count = con.execute(
            "SELECT COUNT(*) FROM stocks WHERE idx=? AND error IS NULL", (idx,)
        ).fetchone()[0]
    return count > 0

# ─────────────────────────────────────────
# INDICATORS (pure Python, no numpy)
# ─────────────────────────────────────────
def ema(prices: list, period: int) -> list[Optional[float]]:
    out = [None] * len(prices)
    if len(prices) < period:
        return out
    k = 2 / (period + 1)
    seed = sum(prices[:period]) / period
    out[period - 1] = seed
    for i in range(period, len(prices)):
        out[i] = prices[i] * k + out[i - 1] * (1 - k)
    return out


def rsi(prices: list, period: int = 14) -> list[Optional[float]]:
    out = [None] * len(prices)
    if len(prices) < period + 1:
        return out
    gains, losses = [], []
    for i in range(1, period + 1):
        d = prices[i] - prices[i - 1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_g = sum(gains) / period
    avg_l = sum(losses) / period
    for i in range(period, len(prices)):
        if i > period:
            d = prices[i] - prices[i - 1]
            avg_g = (avg_g * (period - 1) + max(d, 0)) / period
            avg_l = (avg_l * (period - 1) + max(-d, 0)) / period
        rs = avg_g / avg_l if avg_l else float("inf")
        out[i] = 100 - 100 / (1 + rs)
    return out


def macd_calc(prices: list, fast=12, slow=26, sig=9):
    e_fast = ema(prices, fast)
    e_slow = ema(prices, slow)
    macd_line = [None] * len(prices)
    for i in range(len(prices)):
        if e_fast[i] is not None and e_slow[i] is not None:
            macd_line[i] = e_fast[i] - e_slow[i]
    valid = [(i, v) for i, v in enumerate(macd_line) if v is not None]
    signal_line = [None] * len(prices)
    if len(valid) >= sig:
        vals = [v for _, v in valid]
        e_sig = ema(vals, sig)
        for j, (i, _) in enumerate(valid):
            if e_sig[j] is not None:
                signal_line[i] = e_sig[j]
    return macd_line, signal_line


def bollinger(prices: list, period=20, num_std=2.0):
    upper = [None] * len(prices)
    lower = [None] * len(prices)
    mid   = [None] * len(prices)
    for i in range(period - 1, len(prices)):
        window = prices[i - period + 1:i + 1]
        m = sum(window) / period
        std = (sum((x - m) ** 2 for x in window) / period) ** 0.5
        mid[i] = m
        upper[i] = m + num_std * std
        lower[i] = m - num_std * std
    return upper, mid, lower


def compute_score(closes: list, volumes: list, settings: Optional[dict] = None):
    cfg = validate_scoring_settings(settings or SCORING_SETTINGS)
    if len(closes) < 30:
        return 0, "N/A", [], 0, 0

    e20 = ema(closes, 20)
    e50 = ema(closes, 50)
    e200 = ema(closes, 200)
    rsi_vals = rsi(closes, 14)
    macd_l, macd_s = macd_calc(closes)
    bb_u, _, bb_l = bollinger(closes, 20)

    px = closes[-1]
    rsi_now = next((v for v in reversed(rsi_vals) if v is not None), None)
    macd_now = next((v for v in reversed(macd_l) if v is not None), None)
    macd_sig = next((v for v in reversed(macd_s) if v is not None), None)
    e20_now = next((v for v in reversed(e20) if v is not None), None)
    e50_now = next((v for v in reversed(e50) if v is not None), None)
    e200_now = next((v for v in reversed(e200) if v is not None), None)
    bb_u_now = next((v for v in reversed(bb_u) if v is not None), None)
    bb_l_now = next((v for v in reversed(bb_l) if v is not None), None)

    weights = cfg["weights"]
    signals = []

    def add_signal(key: str, label: str, name: str, detail: str, kind: str):
        signals.append({
            "key": key,
            "label": label,
            "name": name,
            "detail": detail,
            "kind": kind,
            "weight": round(weights.get(key, 1.0), 3),
        })

    rsi_oversold = cfg["rsi"]["oversold"]
    rsi_overbought = cfg["rsi"]["overbought"]

    if rsi_now is not None:
        if rsi_now < rsi_oversold:
            add_signal("rsi", "↑", "RSI Oversold", f"RSI={rsi_now:.1f}", "bull")
        elif rsi_now > rsi_overbought:
            add_signal("rsi", "↓", "RSI Overbought", f"RSI={rsi_now:.1f}", "bear")
        else:
            add_signal("rsi", "→", "RSI Neutral", f"RSI={rsi_now:.1f}", "neut")

    if macd_now is not None and macd_sig is not None:
        if macd_now > macd_sig:
            add_signal("macd", "↑", "MACD Bullish", f"MACD>{macd_sig:.3f}", "bull")
        else:
            add_signal("macd", "↓", "MACD Bearish", f"MACD<{macd_sig:.3f}", "bear")

    if e20_now is not None:
        if px > e20_now:
            add_signal("ema20", "↑", "Above EMA20", f"px>{e20_now:.2f}", "bull")
        else:
            add_signal("ema20", "↓", "Below EMA20", f"px<{e20_now:.2f}", "bear")

    if e50_now is not None:
        if px > e50_now:
            add_signal("ema50", "↑", "Above EMA50", f"px>{e50_now:.2f}", "bull")
        else:
            add_signal("ema50", "↓", "Below EMA50", f"px<{e50_now:.2f}", "bear")

    if e200_now is not None:
        if px > e200_now:
            add_signal("ema200", "↑", "Above EMA200", f"px>{e200_now:.2f}", "bull")
        else:
            add_signal("ema200", "↓", "Below EMA200", f"px<{e200_now:.2f}", "bear")

    if bb_u_now is not None and bb_l_now is not None:
        if px < bb_l_now:
            add_signal("bollinger", "↑", "BB Oversold", "px<BB lower", "bull")
        elif px > bb_u_now:
            add_signal("bollinger", "↓", "BB Overbought", "px>BB upper", "bear")
        else:
            add_signal("bollinger", "→", "BB Neutral", "Inside bands", "neut")

    if e50_now is not None and e200_now is not None:
        if e50_now > e200_now:
            add_signal("cross", "↑", "Golden Cross", "EMA50>EMA200", "bull")
        else:
            add_signal("cross", "↓", "Death Cross", "EMA50<EMA200", "bear")

    bulls = sum(1 for s in signals if s["kind"] == "bull")
    bears = sum(1 for s in signals if s["kind"] == "bear")

    if not signals:
        return 0, "N/A", signals, 0, 0

    bull_weight = sum(s["weight"] for s in signals if s["kind"] == "bull")
    bear_weight = sum(s["weight"] for s in signals if s["kind"] == "bear")
    if cfg["include_neutral_in_total"]:
        total_weight = sum(s["weight"] for s in signals)
    else:
        total_weight = bull_weight + bear_weight

    if total_weight <= 0:
        return 0, "N/A", signals, bulls, bears

    raw = (bull_weight - bear_weight) / total_weight * 100
    thresholds = cfg["thresholds"]

    if raw >= thresholds["strong_buy"]:
        reco = "STRONG BUY"
    elif raw >= thresholds["buy"]:
        reco = "BUY"
    elif raw <= thresholds["strong_sell"]:
        reco = "STRONG SELL"
    elif raw <= thresholds["sell"]:
        reco = "SELL"
    else:
        reco = "NEUTRAL"

    return round(raw, 1), reco, signals, bulls, bears

# Marketstack exchange suffix → yfinance suffix mapping
_YF_SUFFIX = {
    ".XPAR": ".PA",   # Euronext Paris
    ".XAMS": ".AS",   # Euronext Amsterdam
    ".XBRU": ".BR",   # Euronext Brussels
    ".XMIL": ".MI",   # Borsa Italiana
    ".XMAD": ".MC",   # Madrid
    ".XLON": ".L",    # London
    ".XSWX": ".SW",   # SIX Swiss
    ".XFRA": ".DE",   # Frankfurt/XETRA
    ".XETR": ".DE",
}

def ms_to_yf(ticker: str) -> str:
    """Convert Marketstack ticker (e.g. MC.XPAR) to yfinance format (e.g. MC.PA)."""
    for ms_sfx, yf_sfx in _YF_SUFFIX.items():
        if ticker.endswith(ms_sfx):
            return ticker[:-len(ms_sfx)] + yf_sfx
    return ticker  # US tickers have no suffix — same in both


def get_market_cap_yf(ticker: str) -> str:
    """Fetch market cap from yfinance. Returns formatted string like '3.45T' or 'N/A'."""
    try:
        yf_ticker = ms_to_yf(ticker)
        info = yf.Ticker(yf_ticker).info
        mc = info.get("marketCap")
        if mc:
            if mc >= 1e12:
                return f"{mc/1e12:.2f}T"
            elif mc >= 1e9:
                return f"{mc/1e9:.2f}B"
            elif mc >= 1e6:
                return f"{mc/1e6:.2f}M"
            return str(mc)
    except Exception as e:
        print(f"  yfinance market_cap error {ticker}: {e}")
    return "N/A"


def api_get(path: str, params: dict = None, base: str = None) -> Optional[dict]:
    if base is None:
        # Use v1 for EOD (supports all exchanges), v2 for tickers info
        base = BASE_V1 if path.startswith("/eod") else BASE_V2
    p = {"access_key": API_KEY, **(params or {})}
    try:
        r = requests.get(f"{base}{path}", params=p, timeout=15)
        data = r.json()
        if r.status_code == 200 and "error" not in data:
            return data
        err = data.get("error", {}) if isinstance(data, dict) else {}
        print(f"  API {r.status_code} {path} [{base}] \u2192 {err.get('message','') or err}")
    except Exception as e:
        print(f"  API exception {path}: {e}")
    return None


def fetch_one(idx: str, ticker: str, name: str):
    """Fetch 1 year of EOD data + ticker info for one stock, compute score, upsert to DB."""
    now = datetime.utcnow()
    date_to = now.strftime("%Y-%m-%d")
    date_from = (now - timedelta(days=370)).strftime("%Y-%m-%d")

    # Fetch EOD history
    eod_data = api_get("/eod", {
        "symbols": ticker,
        "date_from": date_from,
        "date_to": date_to,
        "limit": 400,
        "sort": "ASC",
    })
    time.sleep(DELAY)

    if not eod_data or "data" not in eod_data or not eod_data["data"]:
        upsert(idx, {
            "idx": idx, "ticker": ticker, "name": name,
            "price": None, "currency": None, "market_cap": "N/A",
            "volume": None, "week_chg": None, "score": None,
            "reco": "N/A", "bulls": 0, "bears": 0, "signals": "[]",
            "updated_at": now.isoformat(), "error": "No data",
        })
        return

    bars = eod_data["data"]
    closes = [b["close"] for b in bars if b.get("close")]
    volumes = [b.get("volume") or 0 for b in bars if b.get("close")]

    if not closes:
        upsert(idx, {
            "idx": idx, "ticker": ticker, "name": name,
            "price": None, "currency": None, "market_cap": "N/A",
            "volume": None, "week_chg": None, "score": None,
            "reco": "N/A", "bulls": 0, "bears": 0, "signals": "[]",
            "updated_at": now.isoformat(), "error": "Empty closes",
        })
        return

    price = closes[-1]
    # derive currency from exchange suffix
    if any(x in ticker for x in (".XPAR", ".XETR", ".XAMS", ".XBRU", ".XMIL", ".XMAD")):
        currency = "EUR"
    elif ".XLON" in ticker:
        currency = "GBp"
    elif ".XSWX" in ticker:
        currency = "CHF"
    else:
        currency = "USD"
    avg_vol = sum(volumes[-20:]) / len(volumes[-20:]) if volumes else 0

    # Weekly change (5 trading days)
    week_chg = None
    if len(closes) >= 6:
        week_chg = round((closes[-1] / closes[-6] - 1) * 100, 2)

    # Score
    score, reco, signals, bulls, bears = compute_score(closes, volumes, SCORING_SETTINGS)

    # Market cap via yfinance (works for all exchanges)
    market_cap = get_market_cap_yf(ticker)
    time.sleep(DELAY)

    upsert(idx, {
        "idx": idx, "ticker": ticker, "name": name,
        "price": round(price, 2), "currency": currency,
        "market_cap": market_cap, "volume": round(avg_vol, 0),
        "week_chg": week_chg, "score": score, "reco": reco,
        "bulls": bulls, "bears": bears, "signals": json.dumps(signals),
        "updated_at": now.isoformat(), "error": None,
    })


# ─────────────────────────────────────────
# REFRESH STATE
# ─────────────────────────────────────────
_refresh_lock = threading.Lock()
_refresh_state = {
    "running": False,
    "idx": None,
    "progress": 0,
    "total": 0,
    "current": "",
    "started_at": None,
    "finished_at": None,
}


def _do_refresh(idx: str, tickers: list):
    global _refresh_state
    total = len(tickers)
    _refresh_state.update({"running": True, "idx": idx, "progress": 0,
                            "total": total, "current": "", "started_at": datetime.utcnow().isoformat()})

    for i, (ticker, name) in enumerate(tickers):
        _refresh_state["current"] = f"{name} ({ticker})"
        _refresh_state["progress"] = i + 1
        try:
            fetch_one(idx, ticker, name)
        except Exception as e:
            upsert(idx, {
                "idx": idx, "ticker": ticker, "name": name,
                "price": None, "currency": None, "market_cap": "N/A",
                "volume": None, "week_chg": None, "score": None,
                "reco": "N/A", "bulls": 0, "bears": 0, "signals": "[]",
                "updated_at": datetime.utcnow().isoformat(), "error": str(e),
            })

    _refresh_state.update({
        "running": False, "progress": total, "current": "Done",
        "finished_at": datetime.utcnow().isoformat(),
    })


def _str_to_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.lower() in ("1", "true", "yes", "on")


def get_stock_by_ticker(idx: str, ticker: str) -> Optional[dict]:
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT * FROM stocks WHERE idx=? AND UPPER(ticker)=UPPER(?) LIMIT 1",
            (idx, ticker),
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    if d.get("signals"):
        try:
            d["signals"] = json.loads(d["signals"])
        except Exception:
            d["signals"] = []
    return d


def get_stocks_for_api(idx: Optional[str] = None) -> list[dict]:
    query = "SELECT * FROM stocks"
    params = []
    if idx:
        query += " WHERE idx=?"
        params.append(idx)
    query += " ORDER BY score DESC NULLS LAST"
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(query, tuple(params)).fetchall()
    output = []
    for row in rows:
        item = dict(row)
        if item.get("signals"):
            try:
                item["signals"] = json.loads(item["signals"])
            except Exception:
                item["signals"] = []
        output.append(item)
    return output


# ─────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html", indices=INDICES)


@app.route("/api/settings/scoring", methods=["GET", "POST"])
def api_settings_scoring():
    global SCORING_SETTINGS

    if request.method == "GET":
        return jsonify({
            "settings": SCORING_SETTINGS,
            "profiles": SCORING_PROFILES,
        })

    payload = request.get_json(silent=True) or {}
    if payload.get("reset"):
        SCORING_SETTINGS = validate_scoring_settings(_json_clone(DEFAULT_SCORING_SETTINGS))
    else:
        merged = _merge_dict(SCORING_SETTINGS, payload)
        requested_profile = payload.get("profile")
        if requested_profile in SCORING_PROFILES:
            if "weights" not in payload:
                merged["weights"] = SCORING_PROFILES[requested_profile]["weights"]
            if "thresholds" not in payload:
                merged["thresholds"] = SCORING_PROFILES[requested_profile]["thresholds"]
        SCORING_SETTINGS = validate_scoring_settings(merged)

    save_scoring_settings(SCORING_SETTINGS)
    return jsonify({
        "ok": True,
        "settings": SCORING_SETTINGS,
        "note": "Settings saved. Run refresh to re-score all stocks.",
    })


@app.route("/api/indices/<idx>/constituents")
def api_index_constituents(idx: str):
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    tickers = [{"ticker": t, "name": n} for t, n in INDICES[idx]["tickers"]]
    return jsonify({
        "index": idx,
        "label": INDICES[idx]["label"],
        "count": len(tickers),
        "constituents": tickers,
    })


@app.route("/api/marketstack/underlyings/<idx>")
def api_marketstack_underlyings(idx: str):
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    if not API_KEY:
        return jsonify({"error": "MARKETSTACK_API_KEY missing"}), 400

    default_exchange_map = {
        "cac40": ["XPAR"],
        "dax40": ["XFRA", "XETR"],
        "nasdaq100": ["XNAS"],
    }
    exchanges = request.args.get("exchanges")
    if exchanges:
        exchange_codes = [e.strip().upper() for e in exchanges.split(",") if e.strip()]
    else:
        exchange_codes = default_exchange_map.get(idx, [])

    limit = max(1, min(1000, _as_int(request.args.get("limit"), 200)))
    max_pages = max(1, min(15, _as_int(request.args.get("max_pages"), 3)))

    candidates_map = {}
    for ex in exchange_codes:
        offset = 0
        for _ in range(max_pages):
            payload = {"exchange": ex, "limit": limit, "offset": offset}
            data = api_get("/tickers", payload, base=BASE_V2) or api_get("/tickers", payload, base=BASE_V1)
            if not data:
                break

            rows = data.get("data", []) if isinstance(data, dict) else []
            if not rows:
                break
            for row in rows:
                symbol = row.get("symbol")
                if not symbol:
                    continue
                candidates_map[symbol] = {
                    "ticker": symbol,
                    "name": row.get("name"),
                    "exchange": ex,
                }

            pagination = data.get("pagination", {}) if isinstance(data, dict) else {}
            total = pagination.get("total")
            count = pagination.get("count") or len(rows)
            offset += count
            if total is not None and offset >= total:
                break
            if count == 0:
                break

    manual = [{"ticker": t, "name": n} for t, n in INDICES[idx]["tickers"]]
    manual_set = {m["ticker"] for m in manual}
    candidates = sorted(candidates_map.values(), key=lambda x: x["ticker"])

    in_manual = [c for c in candidates if c["ticker"] in manual_set]
    return jsonify({
        "index": idx,
        "label": INDICES[idx]["label"],
        "exchanges": exchange_codes,
        "manual_constituents_count": len(manual),
        "marketstack_candidates_count": len(candidates),
        "manual_found_in_candidates": len(in_manual),
        "manual_constituents": manual,
        "marketstack_candidates": candidates,
        "note": "Marketstack /tickers returns exchange universes; no official endpoint provides exact index membership.",
    })


@app.route("/api/v1/stocks")
def api_v1_stocks():
    idx = request.args.get("idx")
    if idx and idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404

    reco = request.args.get("reco")
    min_score = request.args.get("min_score", type=float)
    max_score = request.args.get("max_score", type=float)
    include_errors = _str_to_bool(request.args.get("include_errors"), default=False)
    limit = max(1, min(5000, _as_int(request.args.get("limit"), 500)))

    rows = get_stocks_for_api(idx)
    out = []
    for row in rows:
        if not include_errors and row.get("error"):
            continue
        score = row.get("score")
        if min_score is not None and (score is None or score < min_score):
            continue
        if max_score is not None and (score is None or score > max_score):
            continue
        if reco and row.get("reco") != reco:
            continue
        out.append(row)
        if len(out) >= limit:
            break

    return jsonify({
        "count": len(out),
        "items": out,
        "scoring_settings": SCORING_SETTINGS,
    })


@app.route("/api/v1/stocks/<idx>/<path:ticker>")
def api_v1_stock_detail(idx: str, ticker: str):
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    row = get_stock_by_ticker(idx, ticker)
    if not row:
        return jsonify({"error": "Ticker not found in local DB", "idx": idx, "ticker": ticker}), 404
    return jsonify({
        "index": idx,
        "label": INDICES[idx]["label"],
        "stock": row,
        "scoring_settings": SCORING_SETTINGS,
    })


def _json_export_response(payload: dict, filename: str):
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    resp = make_response(body)
    resp.headers["Content-Type"] = "application/json; charset=utf-8"
    resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


@app.route("/api/export/<idx>.json")
def api_export_index_json(idx: str):
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    include_errors = _str_to_bool(request.args.get("include_errors"), default=True)
    stocks = get_stocks(idx)
    if not include_errors:
        stocks = [s for s in stocks if not s.get("error")]

    now = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    payload = {
        "generated_at_utc": datetime.utcnow().isoformat() + "Z",
        "index": idx,
        "label": INDICES[idx]["label"],
        "stocks_count": len(stocks),
        "scoring_settings": SCORING_SETTINGS,
        "stocks": stocks,
    }
    return _json_export_response(payload, f"screener_{idx}_{now}.json")


@app.route("/api/export/all.json")
def api_export_all_json():
    include_errors = _str_to_bool(request.args.get("include_errors"), default=True)
    payload_indices = {}
    for idx, meta in INDICES.items():
        stocks = get_stocks(idx)
        if not include_errors:
            stocks = [s for s in stocks if not s.get("error")]
        payload_indices[idx] = {
            "label": meta["label"],
            "count": len(stocks),
            "stocks": stocks,
        }

    now = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    payload = {
        "generated_at_utc": datetime.utcnow().isoformat() + "Z",
        "indices": payload_indices,
        "scoring_settings": SCORING_SETTINGS,
    }
    return _json_export_response(payload, f"screener_all_{now}.json")


@app.route("/api/stocks/<idx>")
def api_stocks(idx: str):
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    stocks = get_stocks(idx)
    return jsonify({
        "index": idx,
        "label": INDICES[idx]["label"],
        "stocks": stocks,
        "has_data": len(stocks) > 0,
    })


@app.route("/api/refresh/<idx>", methods=["POST"])
def api_refresh(idx: str):
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    with _refresh_lock:
        if _refresh_state["running"]:
            return jsonify({"error": "Refresh already running", "state": _refresh_state}), 409
        tickers = INDICES[idx]["tickers"]
        t = threading.Thread(target=_do_refresh, args=(idx, tickers), daemon=True)
        t.start()
    return jsonify({"ok": True, "total": len(tickers)})


@app.route("/api/refresh/status")
def api_refresh_status():
    return jsonify(_refresh_state)


@app.route("/api/refresh/<idx>/retry", methods=["POST"])
def api_refresh_retry(idx: str):
    """Re-fetch only stocks that have errors for this index."""
    if idx not in INDICES:
        return jsonify({"error": "Unknown index"}), 404
    with _refresh_lock:
        if _refresh_state["running"]:
            return jsonify({"error": "Refresh already running"}), 409
        all_tickers = {t: n for t, n in INDICES[idx]["tickers"]}
        with sqlite3.connect(DB_PATH) as con:
            rows = con.execute(
                "SELECT ticker FROM stocks WHERE idx=? AND (error IS NOT NULL OR price IS NULL)",
                (idx,)
            ).fetchall()
        failed = [(r[0], all_tickers.get(r[0], r[0])) for r in rows]
        if not failed:
            return jsonify({"ok": True, "message": "No failed stocks to retry", "total": 0})
        t = threading.Thread(target=_do_refresh, args=(idx, failed), daemon=True)
        t.start()
    return jsonify({"ok": True, "total": len(failed), "tickers": [f[0] for f in failed]})


@app.route("/api/test/<path:ticker>")
def api_test_ticker(ticker: str):
    """Quick debug endpoint: test a single ticker."""
    now = datetime.utcnow()
    result = api_get("/eod", {
        "symbols": ticker,
        "date_from": (now - timedelta(days=30)).strftime("%Y-%m-%d"),
        "date_to": now.strftime("%Y-%m-%d"),
        "limit": 10,
    })
    return jsonify({"ticker": ticker, "result": result})


@app.route("/api/config/status")
def api_config_status():
    return jsonify({"has_key": bool(API_KEY)})


@app.route("/api/config/key", methods=["POST"])
def api_config_set_key():
    global API_KEY
    data = request.get_json()
    key = (data or {}).get("key", "").strip()
    if not key:
        return jsonify({"error": "Clé vide"}), 400
    env_path = Path(__file__).parent / ".env"
    lines = []
    if env_path.exists():
        with open(env_path) as f:
            lines = [l for l in f.readlines() if not l.startswith("MARKETSTACK_API_KEY=")]
    lines.append(f"MARKETSTACK_API_KEY={key}\n")
    with open(env_path, "w") as f:
        f.writelines(lines)
    API_KEY = key
    return jsonify({"ok": True})


@app.route("/api/indices")
def api_indices():
    return jsonify([
        {"id": k, "label": v["label"], "flag": v["flag"],
         "count": len(v["tickers"]), "has_data": has_data(k)}
        for k, v in INDICES.items()
    ])


# ─────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("\n  📊  Screener démarré → http://localhost:5001\n")
    app.run(host="0.0.0.0", port=5001, debug=False)
