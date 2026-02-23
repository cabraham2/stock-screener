"""
CLI test complet — teste l'API, les tickers, le scoring, la DB
Usage: python3 cli_test.py
"""
import sys, time, sqlite3, json, requests
from datetime import datetime, timedelta
from pathlib import Path

API_KEY = "33ad37dc8c2944d7bec281e7c9a378ab"
BASE_V1 = "http://api.marketstack.com/v1"
DB_PATH = Path(__file__).parent / "screener.db"

# ── couleurs terminal ──
G  = "\033[92m"
R  = "\033[91m"
Y  = "\033[93m"
B  = "\033[94m"
DIM= "\033[2m"
W  = "\033[0m"
BOLD="\033[1m"

def ok(msg):  print(f"  {G}✓{W}  {msg}")
def err(msg): print(f"  {R}✗{W}  {msg}")
def warn(msg):print(f"  {Y}!{W}  {msg}")
def info(msg):print(f"  {B}→{W}  {msg}")

# ── test samples ──
SAMPLES = {
    "CAC40 (XPAR)": [
        "AIR.XPAR", "MC.XPAR", "SAN.XPAR", "BNP.XPAR",
        "ACA.XPAR", "BN.XPAR", "CA.XPAR",  "EL.XPAR",
        "SU.XPAR",  "OR.XPAR",
    ],
    "DAX40 (XFRA)": [
        "ADS.XFRA", "BMW.XFRA", "SAP.XFRA", "DBK.XFRA",
        "MBG.XFRA", "SIE.XFRA", "ALV.XFRA", "BAS.XFRA",
        "DTE.XFRA", "VOW3.XFRA",
    ],
    "NASDAQ (US)": [
        "AAPL", "MSFT", "NVDA", "AMZN",
        "META", "TSLA", "GOOGL", "AMD",
    ],
}

def test_api_connectivity():
    print(f"\n{BOLD}1. Connectivité API{W}")
    try:
        r = requests.get(f"{BASE_V1}/eod", params={"access_key": API_KEY, "symbols": "AAPL", "limit": 1}, timeout=10)
        if r.status_code == 200:
            ok(f"API v1 répond (status {r.status_code})")
        else:
            err(f"API v1 status {r.status_code}: {r.text[:100]}")
    except Exception as e:
        err(f"API v1 inaccessible: {e}")
        sys.exit(1)

def test_tickers():
    print(f"\n{BOLD}2. Test tickers par indice (EOD 5 jours){W}")
    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    date_from = (datetime.utcnow() - timedelta(days=10)).strftime("%Y-%m-%d")

    results = {}
    for group, tickers in SAMPLES.items():
        print(f"\n  {BOLD}{group}{W}")
        group_ok = 0
        for sym in tickers:
            try:
                r = requests.get(f"{BASE_V1}/eod", params={
                    "access_key": API_KEY, "symbols": sym,
                    "date_from": date_from, "date_to": date_to,
                    "limit": 5, "sort": "DESC"
                }, timeout=10).json()
                rows = r.get("data", [])
                e_msg = r.get("error", {}).get("message", "") if r.get("error") else ""
                if rows and rows[0].get("close"):
                    px = rows[0]["close"]
                    date = rows[0]["date"][:10]
                    ok(f"{sym:<18} px={B}{px:>10.2f}{W}  date={DIM}{date}{W}  ({len(rows)} rows)")
                    group_ok += 1
                else:
                    err(f"{sym:<18} {R}{e_msg or 'no data'}{W}")
            except Exception as ex:
                err(f"{sym:<18} exception: {ex}")
            time.sleep(0.3)
        results[group] = (group_ok, len(tickers))
        status = G if group_ok == len(tickers) else (Y if group_ok > 0 else R)
        print(f"\n  {status}→ {group_ok}/{len(tickers)} OK{W}")
    return results

def test_full_year(symbol="AAPL"):
    print(f"\n{BOLD}3. Test historique 1 an pour {symbol}{W}")
    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    date_from = (datetime.utcnow() - timedelta(days=370)).strftime("%Y-%m-%d")
    r = requests.get(f"{BASE_V1}/eod", params={
        "access_key": API_KEY, "symbols": symbol,
        "date_from": date_from, "date_to": date_to,
        "limit": 400, "sort": "ASC"
    }, timeout=15).json()
    rows = r.get("data", [])
    e = r.get("error", {})
    if not rows:
        err(f"Pas de données: {e.get('message','') if e else 'unknown'}")
        return False
    closes = [b["close"] for b in rows if b.get("close")]
    ok(f"{len(rows)} barres, {len(closes)} closes valides")
    ok(f"Première date : {rows[0]['date'][:10]}")
    ok(f"Dernière date : {rows[-1]['date'][:10]}")
    ok(f"Prix actuel   : {B}{closes[-1]:.2f}{W}")
    ok(f"Min/Max 1 an  : {closes[0]:.2f} / {max(closes):.2f}")
    return True

def test_scoring(symbol="AIR.XPAR"):
    print(f"\n{BOLD}4. Test scoring quant pour {symbol}{W}")
    # inline simplified score
    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    date_from = (datetime.utcnow() - timedelta(days=370)).strftime("%Y-%m-%d")
    r = requests.get(f"{BASE_V1}/eod", params={
        "access_key": API_KEY, "symbols": symbol,
        "date_from": date_from, "date_to": date_to,
        "limit": 400, "sort": "ASC"
    }, timeout=15).json()
    bars = r.get("data", [])
    closes = [b["close"] for b in bars if b.get("close")]
    if len(closes) < 30:
        err(f"Pas assez de données ({len(closes)} closes)")
        return

    # EMA
    def ema(p, n):
        out=[None]*len(p); k=2/(n+1); s=sum(p[:n])/n; out[n-1]=s
        for i in range(n,len(p)): out[i]=p[i]*k+out[i-1]*(1-k)
        return out

    # RSI
    def rsi(p, n=14):
        out=[None]*len(p); ag=al=0
        for i in range(1,n+1):
            d=p[i]-p[i-1]; ag+=max(d,0)/n; al+=max(-d,0)/n
        for i in range(n,len(p)):
            if i>n:
                d=p[i]-p[i-1]; ag=(ag*(n-1)+max(d,0))/n; al=(al*(n-1)+max(-d,0))/n
            rs=ag/al if al else float('inf'); out[i]=100-100/(1+rs)
        return out

    e20=ema(closes,20); e50=ema(closes,50); e200=ema(closes,200); rsi_v=rsi(closes)
    px=closes[-1]
    e20n=next((v for v in reversed(e20) if v),None)
    e50n=next((v for v in reversed(e50) if v),None)
    e200n=next((v for v in reversed(e200) if v),None)
    rsin=next((v for v in reversed(rsi_v) if v),None)

    bulls=bears=0
    sigs=[]
    if rsin:
        if rsin<30: bulls+=1; sigs.append(f"{G}RSI oversold {rsin:.1f}{W}")
        elif rsin>70: bears+=1; sigs.append(f"{R}RSI overbought {rsin:.1f}{W}")
        else: sigs.append(f"{Y}RSI neutral {rsin:.1f}{W}")
    if e20n: (bulls if px>e20n else bears).__class__  # trick: inline
    if e20n: bulls+=(1 if px>e20n else 0); bears+=(0 if px>e20n else 1); sigs.append(f"{'↑ '+G if px>e20n else '↓ '+R}EMA20={e20n:.2f}{W}")
    if e50n: bulls+=(1 if px>e50n else 0); bears+=(0 if px>e50n else 1); sigs.append(f"{'↑ '+G if px>e50n else '↓ '+R}EMA50={e50n:.2f}{W}")
    if e200n: bulls+=(1 if px>e200n else 0); bears+=(0 if px>e200n else 1); sigs.append(f"{'↑ '+G if px>e200n else '↓ '+R}EMA200={e200n:.2f}{W}")
    if e50n and e200n:
        if e50n>e200n: bulls+=1; sigs.append(f"{G}↑ Golden Cross EMA50>EMA200{W}")
        else: bears+=1; sigs.append(f"{R}↓ Death Cross EMA50<EMA200{W}")

    total=bulls+bears
    score=round((bulls-bears)/total*100,1) if total else 0
    if score>=50: reco=f"{G}STRONG BUY{W}"
    elif score>=20: reco=f"{G}BUY{W}"
    elif score<=-50: reco=f"{R}STRONG SELL{W}"
    elif score<=-20: reco=f"{R}SELL{W}"
    else: reco=f"{Y}NEUTRAL{W}"

    ok(f"Prix actuel : {B}{px:.2f}{W}")
    ok(f"RSI(14)     : {rsin:.1f}")
    ok(f"EMA20/50/200: {e20n:.2f} / {e50n:.2f} / {e200n:.2f}")
    for s in sigs: print(f"    {s}")
    print(f"\n  {BOLD}Score: {B}{score:+.1f}{W}  →  Reco: {reco}")

def test_db():
    print(f"\n{BOLD}5. État base de données{W}")
    if not DB_PATH.exists():
        warn("DB introuvable"); return
    con = sqlite3.connect(DB_PATH)
    rows = con.execute("SELECT idx, COUNT(*) total, SUM(error IS NULL) ok, SUM(error IS NOT NULL) err FROM stocks GROUP BY idx").fetchall()
    if not rows:
        warn("DB vide — aucun refresh effectué")
        return
    for idx, total, ok_n, err_n in rows:
        bar = ("█"*int((ok_n or 0)/total*20)).ljust(20)
        color = G if err_n==0 else (Y if ok_n>0 else R)
        print(f"  {idx:<12} {color}{bar}{W} {ok_n or 0}/{total} OK  {R if err_n else ''}{err_n or 0} erreurs{W}")
    # last update
    last = con.execute("SELECT MAX(updated_at) FROM stocks").fetchone()[0]
    if last: ok(f"Dernier update : {last}")

def test_live_refresh():
    print(f"\n{BOLD}6. Test refresh API (3 tickers réels){W}")
    samples = [("AIR.XPAR","Airbus"), ("SAP.XFRA","SAP"), ("AAPL","Apple")]
    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    date_from = (datetime.utcnow() - timedelta(days=370)).strftime("%Y-%m-%d")
    for ticker, name in samples:
        t0 = time.time()
        r = requests.get(f"{BASE_V1}/eod", params={
            "access_key": API_KEY, "symbols": ticker,
            "date_from": date_from, "date_to": date_to,
            "limit": 400, "sort": "ASC"
        }, timeout=15).json()
        elapsed = time.time()-t0
        rows = r.get("data", [])
        closes = [b["close"] for b in rows if b.get("close")]
        e = r.get("error",{})
        if closes:
            ok(f"{name:<22} {len(closes)} closes  px={B}{closes[-1]:.2f}{W}  {DIM}{elapsed:.2f}s{W}")
        else:
            err(f"{name:<22} FAILED: {e.get('message','') if e else 'no data'}")
        time.sleep(0.4)

# ── RUN ALL ──────────────────────────────
print(f"\n{BOLD}{'='*60}")
print(f"  SCREENER — TESTS CLI COMPLETS")
print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"{'='*60}{W}")

test_api_connectivity()
results = test_tickers()
test_full_year("BNP.XPAR")
test_scoring("AIR.XPAR")
test_db()
test_live_refresh()

print(f"\n{BOLD}{'='*60}")
print(f"  RÉSUMÉ")
print(f"{'='*60}{W}")
for group, (ok_n, total) in results.items():
    color = G if ok_n==total else (Y if ok_n>0 else R)
    print(f"  {color}{group:<20} {ok_n}/{total}{W}")
print()
