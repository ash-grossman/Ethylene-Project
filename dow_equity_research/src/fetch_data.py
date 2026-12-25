import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SEC_HEADERS = {
    "User-Agent": "AsherGrossmanResearch/1.0 (asherjgrossman@proton.me)",
    "Accept-Encoding": "gzip, deflate",
}
STD_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

PEERS = {
    "DOW": "0001751788",
    "LYB": "0001489393",
    "WLK": "0001262823",
    "EMN": "0000915389",
    "OLN": "0000074303",
    "CE": "0001306830",
}

PRICE_TICKERS = ["DOW", "LYB", "WLK", "EMN", "OLN", "CE", "BASFY", "XLB", "SPY"]
FRED_SERIES = ["DGS10", "DGS2", "FEDFUNDS", "BAMLC0A4CBBB", "BAMLH0A0HYM2"]

def fetch_sec_companyfacts():
    out_dir = RAW_DIR / "sec_edgar"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for ticker, cik in PEERS.items():
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        try:
            r = requests.get(url, headers=SEC_HEADERS, timeout=30)
            r.raise_for_status()
            out_path = out_dir / f"{ticker}_CIK{cik}_companyfacts.json"
            out_path.write_bytes(r.content)
            summary[ticker] = {"status": "ok", "bytes": len(r.content), "cik": cik}
            print(f"[SEC] {ticker} (CIK {cik}): {len(r.content):,} bytes")
        except Exception as e:
            summary[ticker] = {"status": "error", "error": str(e)}
            print(f"[SEC] {ticker} failed: {e}")
        time.sleep(0.25)
    return summary

def fetch_yahoo_prices():
    out_dir = RAW_DIR / "prices"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for sym in PRICE_TICKERS:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=7y&interval=1d"
        try:
            r = requests.get(url, headers=STD_HEADERS, timeout=20)
            r.raise_for_status()
            res = r.json()["chart"]["result"][0]
            ts = res["timestamp"]
            q = res["indicators"]["quote"][0]
            adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
            out_path = out_dir / f"{sym}.csv"
            rows = 0
            with out_path.open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["date", "open", "high", "low", "close", "adj_close", "volume"])
                for i, t in enumerate(ts):
                    c = q["close"][i]
                    if c is None:
                        continue
                    dt = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")
                    w.writerow([dt, q["open"][i], q["high"][i], q["low"][i], c, adj[i], q["volume"][i]])
                    rows += 1
            summary[sym] = {"status": "ok", "rows": rows}
            print(f"[PRICES] {sym}: {rows} rows")
        except Exception as e:
            summary[sym] = {"status": "error", "error": str(e)}
            print(f"[PRICES] {sym} failed: {e}")
        time.sleep(0.2)
    return summary

def fetch_fred_rates():
    out_dir = RAW_DIR / "fred"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for sid in FRED_SERIES:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        try:
            r = requests.get(url, headers=STD_HEADERS, timeout=20)
            r.raise_for_status()
            lines = r.text.strip().splitlines()
            out_path = out_dir / f"{sid}.csv"
            out_path.write_text(r.text, encoding="utf-8")
            summary[sid] = {"status": "ok", "rows": len(lines) - 1, "last": lines[-1] if lines else ""}
            print(f"[FRED] {sid}: {len(lines)-1} rows | last: {lines[-1]}")
        except Exception as e:
            summary[sid] = {"status": "error", "error": str(e)}
            print(f"[FRED] {sid} failed: {e}")
        time.sleep(0.15)
    return summary

def main():
    manifest = {
        "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sec_edgar": fetch_sec_companyfacts(),
        "prices": fetch_yahoo_prices(),
        "fred": fetch_fred_rates(),
    }
    (RAW_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Data acquisition complete.")

if __name__ == "__main__":
    main()
