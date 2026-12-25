import json
import time
from pathlib import Path
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

STD_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

FRED_SERIES = [
    "DCOILBRENTEU",
    "DCOILWTICO",
    "DHHNGSP",
    "DPROPANEMBTX",
    "MCOILBRENTEU",
    "MHHNGSP",
    "PCU325110325110",
    "PCU325211325211",
    "WPU066",
    "WPU06",
    "PCU3251103251101",
    "HOUST",
    "INDPRO",
    "IPMAN",
    "IPG325S",
    "IPG3252S",
    "IPG326S",
    "CAPUTLG325S",
    "CAPUTLG3252S",
    "DEXUSEU",
    "DEXCHUS",
]

def fetch_fred():
    out_dir = RAW_DIR / "fred"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for sid in FRED_SERIES:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        try:
            r = requests.get(url, headers=STD_HEADERS, timeout=20)
            if r.status_code == 200 and len(r.text) > 50 and "observation_date" in r.text[:100].lower() or "date" in r.text[:100].lower():
                lines = r.text.strip().splitlines()
                (out_dir / f"{sid}.csv").write_text(r.text, encoding="utf-8")
                summary[sid] = {"status": "ok", "rows": len(lines) - 1, "last": lines[-1]}
                print(f"[FRED] {sid}: {len(lines)-1} rows | last: {lines[-1]}")
            else:
                summary[sid] = {"status": f"http_{r.status_code}"}
                print(f"[FRED] {sid}: HTTP {r.status_code}")
        except Exception as e:
            summary[sid] = {"status": "error", "error": str(e)}
            print(f"[FRED] {sid} failed: {e}")
        time.sleep(0.12)
    return summary

def fetch_eia_steo():
    out_dir = RAW_DIR / "eia"
    out_dir.mkdir(parents=True, exist_ok=True)
    urls = {
        "STEO_m.xlsx": "https://www.eia.gov/outlooks/steo/xls/STEO_m.xlsx",
        "steo_full_csv": "https://www.eia.gov/outlooks/steo/data/browser/csv/STEO_full.csv",
    }
    summary = {}
    for name, url in urls.items():
        try:
            r = requests.get(url, headers=STD_HEADERS, timeout=30)
            if r.status_code == 200 and len(r.content) > 5000:
                (out_dir / name).write_bytes(r.content)
                summary[name] = {"status": "ok", "bytes": len(r.content)}
                print(f"[EIA] {name}: {len(r.content):,} bytes")
            else:
                summary[name] = {"status": f"http_{r.status_code}", "bytes": len(r.content)}
                print(f"[EIA] {name}: HTTP {r.status_code} ({len(r.content)} bytes)")
        except Exception as e:
            summary[name] = {"status": "error", "error": str(e)}
            print(f"[EIA] {name} FAILED: {e}")
    return summary

def main():
    manifest = {
        "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fred": fetch_fred(),
        "eia": fetch_eia_steo(),
    }
    (RAW_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Data acquisition complete.")

if __name__ == "__main__":
    main()
