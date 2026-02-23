"""
Full batch CLI test — CAC40 / DAX40 / NASDAQ100
Batches 10 tickers per API call for speed.
Usage: python full_test.py
"""

import sys
import time
import requests
from datetime import datetime, timedelta

API_KEY  = "33ad37dc8c2944d7bec281e7c9a378ab"
BASE_V1  = "http://api.marketstack.com/v1"
DATE_FROM = (datetime.utcnow() - timedelta(days=10)).strftime("%Y-%m-%d")
BATCH    = 10   # tickers per API call

# ── Tickers ───────────────────────────────────────────────────────────────────

CAC40 = [
    ("AI.XPAR","Air Liquide"),("AIR.XPAR","Airbus"),("ALO.XPAR","Alstom"),
    ("ACA.XPAR","Crédit Agricole"),("BN.XPAR","Danone"),("BNP.XPAR","BNP Paribas"),
    ("CA.XPAR","Carrefour"),("CAP.XPAR","Capgemini"),("CS.XPAR","AXA"),
    ("DSY.XPAR","Dassault Systèmes"),("EDEN.XPAR","Edenred"),("EL.XPAR","EssilorLuxottica"),
    ("ENGI.XPAR","Engie"),("ERF.XPAR","Eurofins"),("GLE.XPAR","Société Générale"),
    ("HO.XPAR","Thales"),("KER.XPAR","Kering"),("LHN.XPAR","Holcim"),
    ("LR.XPAR","Legrand"),("MC.XPAR","LVMH"),("ML.XPAR","Michelin"),
    ("MT.XPAR","ArcelorMittal"),("OR.XPAR","L'Oréal"),("ORA.XPAR","Orange"),
    ("PUB.XPAR","Publicis"),("RI.XPAR","Pernod Ricard"),("RMS.XPAR","Hermès"),
    ("RNO.XPAR","Renault"),("SAF.XPAR","Safran"),("SAN.XPAR","Sanofi"),
    ("SGO.XPAR","Saint-Gobain"),("STM.XPAR","STMicro"),("SU.XPAR","Schneider"),
    ("TEP.XPAR","Teleperformance"),("TTE.XPAR","TotalEnergies"),("URW.XPAR","Unibail"),
    ("VIE.XPAR","Veolia"),("VIV.XPAR","Vivendi"),("DG.XPAR","Vinci"),
    ("EN.XPAR","Bouygues"),
]

DAX40 = [
    ("ADS.XFRA","Adidas"),("AIR.XFRA","Airbus DE"),("ALV.XFRA","Allianz"),
    ("BAS.XFRA","BASF"),("BAYN.XFRA","Bayer"),("BEI.XFRA","Beiersdorf"),
    ("BMW.XFRA","BMW"),("BNR.XFRA","Brenntag"),("CBK.XFRA","Commerzbank"),
    ("CON.XFRA","Continental"),("DB1.XFRA","Deutsche Börse"),("DBK.XFRA","Deutsche Bank"),
    ("DHL.XFRA","DHL Group"),("DTG.XFRA","Daimler Truck"),("DTE.XFRA","Deutsche Telekom"),
    ("EOAN.XFRA","E.ON"),("FRE.XFRA","Fresenius"),("HEI.XFRA","Heidelberg Mat."),
    ("HEN3.XFRA","Henkel"),("HNR1.XFRA","Hannover Rück"),("IFX.XFRA","Infineon"),
    ("MBG.XFRA","Mercedes-Benz"),("MRK.XFRA","Merck KGaA"),("MTX.XFRA","MTU Aero"),
    ("MUV2.XFRA","Munich Re"),("PAG.XFRA","Porsche AG"),("PAH3.XFRA","Porsche SE"),
    ("QIA.XFRA","QIAGEN"),("RWE.XFRA","RWE"),("SAP.XFRA","SAP"),
    ("SRT.XFRA","Sartorius"),("SIE.XFRA","Siemens"),("ENR.XFRA","Siemens Energy"),
    ("SHL.XFRA","Siemens Healthineers"),("SY1.XFRA","Symrise"),("VNA.XFRA","Vonovia"),
    ("VOW3.XFRA","Volkswagen"),("ZAL.XFRA","Zalando"),("1COV.XFRA","Covestro"),
    ("FME.XFRA","Fresenius MC"),
]

NASDAQ100 = [
    ("AAPL","Apple"),("MSFT","Microsoft"),("NVDA","NVIDIA"),("AMZN","Amazon"),
    ("META","Meta"),("GOOGL","Alphabet A"),("GOOG","Alphabet C"),("TSLA","Tesla"),
    ("AVGO","Broadcom"),("COST","Costco"),("NFLX","Netflix"),("ASML","ASML"),
    ("AZN","AstraZeneca"),("TMUS","T-Mobile"),("AMD","AMD"),("PEP","PepsiCo"),
    ("LIN","Linde"),("CSCO","Cisco"),("ADBE","Adobe"),("TXN","Texas Instruments"),
    ("QCOM","Qualcomm"),("AMGN","Amgen"),("INTU","Intuit"),("ISRG","Intuitive Surgical"),
    ("BKNG","Booking"),("AMAT","Applied Materials"),("MU","Micron"),("HON","Honeywell"),
    ("LRCX","Lam Research"),("ADI","Analog Devices"),("PANW","Palo Alto"),
    ("SBUX","Starbucks"),("GILD","Gilead"),("MELI","MercadoLibre"),("MDLZ","Mondelez"),
    ("ADP","ADP"),("CRWD","CrowdStrike"),("KLAC","KLA Corp"),("SNPS","Synopsys"),
    ("CDNS","Cadence"),("REGN","Regeneron"),("CTAS","Cintas"),("ABNB","Airbnb"),
    ("CSX","CSX"),("ORLY","O'Reilly"),("NXPI","NXP Semi"),("WDAY","Workday"),
    ("FTNT","Fortinet"),("MRVL","Marvell"),("KDP","Keurig Dr Pepper"),("PAYX","Paychex"),
    ("FAST","Fastenal"),("DXCM","DexCom"),("MNST","Monster Beverage"),("ROST","Ross Stores"),
    ("ODFL","Old Dominion"),("IDXX","IDEXX"),("VRSK","Verisk"),("CPRT","Copart"),
    ("TEAM","Atlassian"),("ZS","Zscaler"),("EA","EA"),("GEHC","GE Healthcare"),
    ("ON","ON Semi"),("DDOG","Datadog"),("FANG","Diamondback Energy"),("XEL","Xcel Energy"),
    ("CSGP","CoStar"),("ANSS","Ansys"),("BIIB","Biogen"),("DLTR","Dollar Tree"),
    ("TTD","The Trade Desk"),("ILMN","Illumina"),("ALGN","Align Tech"),
    ("ENPH","Enphase"),("SIRI","Sirius XM"),("WBA","Walgreens"),("OKTA","Okta"),
    ("RIVN","Rivian"),("LCID","Lucid"),("WBD","Warner Bros"),("MRNA","Moderna"),
    ("ARM","Arm Holdings"),
]

# ── Batch fetch ────────────────────────────────────────────────────────────────

def fetch_batch(tickers: list[str]) -> dict[str, dict]:
    """Fetch EOD data for a batch of tickers; returns {ticker: {price, date, rows}}."""
    symbols = ",".join(tickers)
    try:
        r = requests.get(
            f"{BASE_V1}/eod",
            params={"access_key": API_KEY, "symbols": symbols,
                    "date_from": DATE_FROM, "limit": len(tickers) * 5},
            timeout=15,
        )
        data = r.json()
    except Exception as e:
        return {t: {"error": str(e)} for t in tickers}

    if "error" in data:
        return {t: {"error": data["error"].get("message", "API error")} for t in tickers}

    # Group rows by ticker
    by_ticker: dict[str, list] = {t: [] for t in tickers}
    for row in data.get("data", []):
        s = row.get("symbol", "")
        if s in by_ticker:
            by_ticker[s].append(row)

    result = {}
    for t in tickers:
        rows = by_ticker[t]
        if rows:
            latest = sorted(rows, key=lambda x: x.get("date", ""), reverse=True)[0]
            result[t] = {
                "price": latest.get("close") or latest.get("adj_close"),
                "date":  latest.get("date", "")[:10],
                "rows":  len(rows),
            }
        else:
            result[t] = {"error": "no data"}
    return result


# ── Test one index ─────────────────────────────────────────────────────────────

def test_index(label: str, tickers: list[tuple[str, str]]) -> tuple[int, int]:
    """Prints results for one index. Returns (ok, total)."""
    print(f"\n  {'─'*60}")
    print(f"  {label}  ({len(tickers)} tickers, batch={BATCH})")
    print(f"  {'─'*60}")

    ok = 0
    fail = 0
    ticker_list = [t for t, _ in tickers]
    name_map    = {t: n for t, n in tickers}

    batches = [ticker_list[i:i+BATCH] for i in range(0, len(ticker_list), BATCH)]

    for batch in batches:
        results = fetch_batch(batch)
        for ticker in batch:
            name = name_map[ticker]
            info = results[ticker]
            if "error" in info:
                print(f"  ✗  {ticker:<18} {name:<26}  ERROR: {info['error']}")
                fail += 1
            else:
                px   = info["price"]
                date = info["date"]
                rows = info["rows"]
                print(f"  ✓  {ticker:<18} {name:<26}  px={px:>10.2f}  date={date}  ({rows} rows)")
                ok += 1
        if batch != batches[-1]:
            time.sleep(0.5)   # polite pause between batches

    print(f"\n  → {ok}/{len(tickers)} OK  |  {fail} errors")
    return ok, fail


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print(f"\n{'═'*64}")
    print(f"  FULL SCREENER TEST  —  {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"  date_from = {DATE_FROM}")
    print(f"{'═'*64}")

    total_ok = 0
    total_fail = 0

    for label, tickers in [("CAC40 (XPAR)", CAC40), ("DAX40 (XFRA)", DAX40), ("NASDAQ100", NASDAQ100)]:
        ok, fail = test_index(label, tickers)
        total_ok   += ok
        total_fail += fail

    total = total_ok + total_fail
    print(f"\n{'═'*64}")
    print(f"  TOTAL  {total_ok}/{total} OK  |  {total_fail} errors")
    print(f"{'═'*64}\n")


if __name__ == "__main__":
    main()
