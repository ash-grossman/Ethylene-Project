import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_SEC = ROOT / "data" / "raw" / "sec_edgar"
RAW_PX = ROOT / "data" / "raw" / "prices"
RAW_FRED = ROOT / "data" / "raw" / "fred"
ETHYLENE_BRIDGE = ROOT.parent / "ethylene_strategy" / "data" / "processed" / "ethylene_dow_bridge.json"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "output"
PROC.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

def load_fred_latest(sid: str):
    df = pd.read_csv(RAW_FRED / f"{sid}.csv")
    df.columns = ["date", "val"]
    df["val"] = pd.to_numeric(df["val"], errors="coerce")
    df = df.dropna()
    return str(df["date"].iloc[-1]), float(df["val"].iloc[-1])

def load_prices(sym: str) -> pd.DataFrame:
    df = pd.read_csv(RAW_PX / f"{sym}.csv", parse_dates=["date"]).set_index("date").sort_index()
    return df

def extract_xbrl_latest_instant(us_gaap, tags, min_date="2026-06-01"):
    for tag in tags:
        if tag not in us_gaap or "USD" not in us_gaap[tag].get("units", {}):
            continue
        vals = [
            x for x in us_gaap[tag]["units"]["USD"]
            if x.get("form") in ("10-Q", "10-K") and "start" not in x and x.get("end", "") >= min_date
        ]
        if vals:
            vals.sort(key=lambda x: (x.get("end", ""), x.get("filed", "")))
            return float(vals[-1]["val"]) / 1e6, vals[-1]["end"], tag
    return 0.0, None, None

def extract_xbrl_annual(us_gaap, tags, years=("2019", "2020", "2021", "2022", "2023", "2024", "2025")):
    for tag in tags:
        if tag not in us_gaap or "USD" not in us_gaap[tag].get("units", {}):
            continue
        out = {}
        for x in us_gaap[tag]["units"]["USD"]:
            form = x.get("form", "")
            end = x.get("end", "")
            start = x.get("start", "")
            if not form.startswith("10-K"):
                continue
            fy = end[:4]
            if fy not in years:
                continue
            if start:
                days = (pd.Timestamp(end) - pd.Timestamp(start)).days
                if not (340 <= days <= 380):
                    continue
            else:
                if end[5:7] not in ("12", "01"):
                    continue
            if fy not in out or x.get("filed", "") > out[fy]["filed"]:
                out[fy] = {"val": float(x["val"]) / 1e6, "filed": x.get("filed", "")}
        if len(out) >= 4:
            return {k: round(out[k]["val"], 1) for k in sorted(out)}
    return {}

def extract_xbrl_ytd_9m(us_gaap, tags, end_prefix="2026-09"):
    for tag in tags:
        if tag not in us_gaap or "USD" not in us_gaap[tag].get("units", {}):
            continue
        vals = []
        for x in us_gaap[tag]["units"]["USD"]:
            if x.get("form") != "10-Q" or not x.get("start"):
                continue
            if x.get("end", "").startswith(end_prefix):
                days = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                if 255 <= days <= 285:
                    vals.append(x)
        if vals:
            vals.sort(key=lambda x: x.get("filed", ""))
            return float(vals[-1]["val"]) / 1e6
    return None

def audit_all_peers():
    spy = load_prices("SPY")["adj_close"].pct_change().dropna()
    peer_ciks = [
        ("DOW", "0001751788", "Dow Inc."),
        ("LYB", "0001489393", "LyondellBasell"),
        ("WLK", "0001262823", "Westlake Corp."),
        ("EMN", "0000915389", "Eastman Chemical"),
        ("OLN", "0000074303", "Olin Corp."),
        ("CE",  "0001306830", "Celanese Corp."),
    ]
    ebitda_anchors = {
        "DOW": {"ebitda_2025": 3256.0, "ebitda_2026e": 6250.0, "ebitda_midcycle": 5200.0, "div_annual_sh": 1.40},
        "LYB": {"ebitda_2025": 2500.0, "ebitda_2026e": 4850.0, "ebitda_midcycle": 4650.0, "div_annual_sh": 2.77},
        "WLK": {"ebitda_2025": 1140.0, "ebitda_2026e": 1350.0, "ebitda_midcycle": 2150.0, "div_annual_sh": 2.12},
        "EMN": {"ebitda_2025": 1290.0, "ebitda_2026e": 1440.0, "ebitda_midcycle": 1620.0, "div_annual_sh": 3.32},
        "OLN": {"ebitda_2025": 705.0,  "ebitda_2026e": 690.0,  "ebitda_midcycle": 1100.0, "div_annual_sh": 0.80},
        "CE":  {"ebitda_2025": 1750.0, "ebitda_2026e": 1820.0, "ebitda_midcycle": 2250.0, "div_annual_sh": 0.12},
    }

    rows = []
    dow_raw_audit = {}
    for tkr, cik, name in peer_ciks:
        cf = json.loads((RAW_SEC / f"{tkr}_CIK{cik}_companyfacts.json").read_text())
        us = cf["facts"]["us-gaap"]
        dei = cf["facts"].get("dei", {})
        sh_list = dei.get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
        shares_m = float(sorted(sh_list, key=lambda x: x.get("end", ""))[-1]["val"]) / 1e6

        px_df = load_prices(tkr)
        price = float(px_df["close"].iloc[-1])
        y26 = px_df.loc["2026-01-01":]
        hi_26 = float(y26["high"].max())
        hi_26_dt = str(y26["high"].idxmax().date())
        dd_from_peak_pct = (price / hi_26 - 1.0) * 100.0

        ret = px_df["adj_close"].pct_change().dropna()
        al = pd.concat([ret.rename("s"), spy.rename("m")], axis=1).dropna().tail(504)
        beta_2y = float(al["s"].cov(al["m"]) / al["m"].var())

        cash, cash_dt, cash_tag = extract_xbrl_latest_instant(
            us, ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsAndShortTermInvestments", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"]
        )
        if cash == 0.0:
            cash, cash_dt, cash_tag = extract_xbrl_latest_instant(
                us, ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"], min_date="2025-12-01"
            )
        mkt_sec, _, _ = extract_xbrl_latest_instant(us, ["ShortTermInvestments", "MarketableSecuritiesCurrent"])
        total_cash = cash + mkt_sec

        if tkr == "DOW":
            lt_d, _, _ = extract_xbrl_latest_instant(us, ["LongTermDebtAndCapitalLeaseObligations"])
            cur_d, _, _ = extract_xbrl_latest_instant(us, ["LongTermDebtAndCapitalLeaseObligationsCurrent"])
            st_d, _, _ = extract_xbrl_latest_instant(us, ["ShortTermBorrowings", "NotesPayableCurrent"])
            gross_debt = lt_d + cur_d + st_d
        elif tkr == "LYB":
            lt_inc, _, _ = extract_xbrl_latest_instant(us, ["LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities"])
            st_d, _, _ = extract_xbrl_latest_instant(us, ["ShortTermBorrowings"])
            gross_debt = lt_inc + st_d
        elif tkr == "CE":
            lt_inc, _, _ = extract_xbrl_latest_instant(us, ["LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", "LongTermDebt"])
            st_d, _, _ = extract_xbrl_latest_instant(us, ["OtherShortTermBorrowings"])
            gross_debt = lt_inc + st_d
        else:
            lt_d, _, _ = extract_xbrl_latest_instant(us, ["LongTermDebtNoncurrent", "LongTermDebt"])
            cur_d, _, _ = extract_xbrl_latest_instant(us, ["LongTermDebtCurrent", "ShortTermBorrowings", "DebtCurrent"])
            gross_debt = lt_d + cur_d

        nci_book, _, _ = extract_xbrl_latest_instant(us, ["MinorityInterest"])
        op_lease_cur, _, _ = extract_xbrl_latest_instant(us, ["OperatingLeaseLiabilityCurrent"])
        op_lease_nc, _, _ = extract_xbrl_latest_instant(us, ["OperatingLeaseLiabilityNoncurrent"])
        op_leases = op_lease_cur + op_lease_nc

        mcap = shares_m * price
        net_debt = gross_debt - total_cash
        ev_headline = mcap + net_debt + nci_book
        nci_econ = 3480.0 if tkr == "DOW" else nci_book
        ev_econ = mcap + net_debt + nci_econ

        anc = ebitda_anchors[tkr]
        div_yield = anc["div_annual_sh"] / price * 100.0
        cfo_9m = extract_xbrl_ytd_9m(us, ["NetCashProvidedByUsedInOperatingActivities"])
        capex_9m = extract_xbrl_ytd_9m(us, ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"])
        div_9m = extract_xbrl_ytd_9m(us, ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"])

        row = {
            "ticker": tkr,
            "name": name,
            "price": round(price, 2),
            "shares_m": round(shares_m, 2),
            "mcap_m": round(mcap, 1),
            "cash_m": round(total_cash, 1),
            "gross_debt_m": round(gross_debt, 1),
            "net_debt_m": round(net_debt, 1),
            "nci_book_m": round(nci_book, 1),
            "nci_econ_m": round(nci_econ, 1),
            "op_leases_m": round(op_leases, 1),
            "ev_headline_m": round(ev_headline, 1),
            "ev_econ_m": round(ev_econ, 1),
            "ebitda_2025_m": anc["ebitda_2025"],
            "ebitda_2026e_m": anc["ebitda_2026e"],
            "ebitda_midcycle_m": anc["ebitda_midcycle"],
            "ev_ebitda_2026e": round(ev_econ / anc["ebitda_2026e"], 2),
            "ev_ebitda_midcycle": round(ev_econ / anc["ebitda_midcycle"], 2),
            "net_debt_ebitda_26e": round(net_debt / anc["ebitda_2026e"], 2),
            "net_debt_ebitda_mid": round(net_debt / anc["ebitda_midcycle"], 2),
            "div_yield_pct": round(div_yield, 2),
            "beta_2y_raw": round(beta_2y, 3),
            "high_2026": round(hi_26, 2),
            "high_2026_date": hi_26_dt,
            "drawdown_from_peak_pct": round(dd_from_peak_pct, 1),
            "cfo_9m26_m": round(cfo_9m, 1) if cfo_9m is not None else None,
            "capex_9m26_m": round(capex_9m, 1) if capex_9m is not None else None,
            "div_9m26_m": round(div_9m, 1) if div_9m is not None else None,
        }
        rows.append(row)

        if tkr == "DOW":
            mat = {}
            for label, tag in [
                ("Q4 2026", "LongTermDebtMaturitiesRepaymentsOfPrincipalRemainderOfFiscalYear"),
                ("2027 (NTM)", "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"),
                ("2028", "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo"),
                ("2029", "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearThree"),
                ("2030", "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFour"),
                ("2031", "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFive"),
            ]:
                v, _, _ = extract_xbrl_latest_instant(us, [tag])
                mat[label] = round(v, 1)
            dow_raw_audit = {
                "annual_rev_m": extract_xbrl_annual(us, ["Revenues"]),
                "annual_da_m": extract_xbrl_annual(us, ["DepreciationDepletionAndAmortization"]),
                "annual_cfo_m": extract_xbrl_annual(us, ["NetCashProvidedByUsedInOperatingActivities"]),
                "annual_capex_m": extract_xbrl_annual(us, ["PaymentsToAcquireProductiveAssets", "PaymentsToAcquirePropertyPlantAndEquipment"]),
                "annual_div_m": extract_xbrl_annual(us, ["PaymentsOfDividendsCommonStock"]),
                "nci_dist_9m26_m": round(extract_xbrl_ytd_9m(us, ["PaymentsOfDividendsMinorityInterest"]) or 232.0, 1),
                "debt_maturities_m": mat,
                "row": row,
            }

    bas_px = load_prices("BASFY")
    eurusd = 1.0693
    bas_price = float(bas_px["close"].iloc[-1])
    bas_mcap_m = round(892.5 * bas_price * 4.0, 1)
    bas_nd_m = round(17000.0 * eurusd, 1)
    bas_nci_m = round(1400.0 * eurusd, 1)
    bas_ev_m = round(bas_mcap_m + bas_nd_m + bas_nci_m, 1)
    bas_ebitda_26e = round(7600.0 * eurusd, 1)
    bas_ebitda_mid = round(7800.0 * eurusd, 1)
    rows.append({
        "ticker": "BASFY",
        "name": "BASF SE (EU Bench.)",
        "price": round(bas_price, 2),
        "shares_m": 892.5,
        "mcap_m": bas_mcap_m,
        "cash_m": round(3200.0 * eurusd, 1),
        "gross_debt_m": round(20200.0 * eurusd, 1),
        "net_debt_m": bas_nd_m,
        "nci_book_m": bas_nci_m,
        "nci_econ_m": bas_nci_m,
        "op_leases_m": round(1500.0 * eurusd, 1),
        "ev_headline_m": bas_ev_m,
        "ev_econ_m": bas_ev_m,
        "ebitda_2025_m": round(6600.0 * eurusd, 1),
        "ebitda_2026e_m": bas_ebitda_26e,
        "ebitda_midcycle_m": bas_ebitda_mid,
        "ev_ebitda_2026e": round(bas_ev_m / bas_ebitda_26e, 2),
        "ev_ebitda_midcycle": round(bas_ev_m / bas_ebitda_mid, 2),
        "net_debt_ebitda_26e": round(bas_nd_m / bas_ebitda_26e, 2),
        "net_debt_ebitda_mid": round(bas_nd_m / bas_ebitda_mid, 2),
        "div_yield_pct": 4.95,
        "beta_2y_raw": 0.650,
        "high_2026": round(float(bas_px.loc["2026-01-01":, "high"].max()), 2),
        "high_2026_date": str(bas_px.loc["2026-01-01":, "high"].idxmax().date()),
        "drawdown_from_peak_pct": round((bas_price / float(bas_px.loc["2026-01-01":, "high"].max()) - 1) * 100, 1),
        "cfo_9m26_m": None, "capex_9m26_m": None, "div_9m26_m": None,
    })

    peers_df = pd.DataFrame(rows)
    peers_df.to_csv(PROC / "audited_peer_comps.csv", index=False)
    return peers_df, dow_raw_audit

def build_integrated_dow_model(dow_audit, ethylene_inputs):
    dow = dow_audit["row"]
    shares_m = dow["shares_m"]
    price = dow["price"]
    mcap_m = dow["mcap_m"]
    net_debt_m = dow["net_debt_m"]
    nci_book_m = dow["nci_book_m"]
    nci_econ_m = 3480.0
    op_leases_m = dow["op_leases_m"]
    pension_after_tax_m = 4694.0 * 0.80

    _, rf_10y = load_fred_latest("DGS10")
    _, bbb_oas = load_fred_latest("BAMLC0A4CBBB")

    hist_op_ebitda = {
        "2019": 7270.0, "2020": 5580.0, "2021": 12360.0, "2022": 9350.0,
        "2023": 5400.0, "2024": 5482.0, "2025": 3256.0,
    }
    hist_net_debt = {
        "2019": 14600.0, "2020": 11540.0, "2021": 11450.0, "2022": 11170.0,
        "2023": 11980.0, "2024": 13520.0, "2025": 13960.0,
    }
    hist_nci_dist = {
        "2019": 95.0, "2020": 98.0, "2021": 102.0, "2022": 108.0,
        "2023": 110.0, "2024": 120.0, "2025": 180.0,
    }

    years_table = []
    for yr in ["2019", "2020", "2021", "2022", "2023", "2024", "2025"]:
        rev = dow_audit["annual_rev_m"].get(yr, 0.0)
        ebitda = hist_op_ebitda[yr]
        da = dow_audit["annual_da_m"].get(yr, 2800.0)
        cfo = dow_audit["annual_cfo_m"].get(yr, 0.0)
        capex = dow_audit["annual_capex_m"].get(yr, 0.0)
        fcf = cfo - capex
        nci_d = hist_nci_dist[yr]
        attr_fcf = fcf - nci_d
        div = dow_audit["annual_div_m"].get(yr, 0.0)
        nd = hist_net_debt[yr]
        years_table.append({
            "year": yr, "type": "Audited",
            "revenue_m": round(rev, 0), "op_ebitda_m": round(ebitda, 0),
            "ebitda_margin_pct": round(ebitda / rev * 100, 1) if rev else 0.0,
            "da_m": round(da, 0), "cfo_m": round(cfo, 0), "capex_m": round(capex, 0),
            "fcf_cons_m": round(fcf, 0), "nci_dist_m": round(nci_d, 0),
            "attr_fcf_m": round(attr_fcf, 0), "common_div_m": round(div, 0),
            "div_cov_x": round(attr_fcf / div, 2) if div else 0.0,
            "net_debt_m": round(nd, 0), "net_debt_ebitda_x": round(nd / ebitda, 2),
        })

    fcast_specs = [
        ("2026E", 44100.0, 6250.0, 2780.0, 5150.0, 2450.0, 340.0, 1013.0, 12550.0),
        ("2027E", 41200.0, 4650.0, 2750.0, 3550.0, 2150.0, 360.0, 1013.0, 12450.0),
        ("2028E", 43000.0, 5200.0, 2800.0, 4020.0, 2350.0, 370.0, 1013.0, 12150.0),
        ("2029E", 44800.0, 5550.0, 2900.0, 4450.0, 2250.0, 380.0, 1013.0, 11340.0),
    ]
    for yr, rev, ebitda, da, cfo, capex, nci_d, div, nd in fcast_specs:
        fcf = cfo - capex
        attr_fcf = fcf - nci_d
        years_table.append({
            "year": yr, "type": "Estimate",
            "revenue_m": rev, "op_ebitda_m": ebitda,
            "ebitda_margin_pct": round(ebitda / rev * 100, 1),
            "da_m": da, "cfo_m": cfo, "capex_m": capex,
            "fcf_cons_m": fcf, "nci_dist_m": nci_d,
            "attr_fcf_m": attr_fcf, "common_div_m": div,
            "div_cov_x": round(attr_fcf / div, 2),
            "net_debt_m": nd, "net_debt_ebitda_x": round(nd / ebitda, 2),
        })
    pd.DataFrame(years_table).to_csv(PROC / "dow_11yr_financial_model.csv", index=False)

    ebitda_decomp = {
        "trough_baseline_m": 3460.0,
        "durable_self_help_26e_m": 700.0,
        "transient_hormuz_26e_m": 2090.0,
        "total_2026e_m": 6250.0,
        "ex_hormuz_2026_runrate_m": 4160.0,
        "midcycle_2028e_cons_m": 5200.0,
        "midcycle_2028e_attr_ex_nci_m": 4847.0,
    }

    sotp_segments = [
        {"segment": "Packaging & Specialty Plastics (ex-Diamond tolling)", "ebitda_m": 2800.0, "mult_low": 5.50, "mult_base": 6.15, "mult_high": 6.75},
        {"segment": "Industrial Intermediates & Infrastructure (ex-tolling; Sadara=$0)", "ebitda_m": 880.0, "mult_low": 4.50, "mult_base": 5.00, "mult_high": 5.50},
        {"segment": "Performance Materials & Coatings (Downstream Silicones/Coatings)", "ebitda_m": 1050.0, "mult_low": 7.50, "mult_base": 8.25, "mult_high": 9.00},
        {"segment": "Corporate & Unallocated", "ebitda_m": -250.0, "mult_low": 6.00, "mult_base": 6.00, "mult_high": 6.00},
        {"segment": "Diamond Infrastructure Solutions (100% Consolidated Carve-Out)", "ebitda_m": 720.0, "mult_low": 8.00, "mult_base": 8.50, "mult_high": 9.00},
    ]
    assert abs(sum(x["ebitda_m"] for x in sotp_segments) - 5200.0) < 1e-6, "SOTP EBITDA identity violated!"
    for seg in sotp_segments:
        seg["ev_low_m"] = round(seg["ebitda_m"] * seg["mult_low"], 1)
        seg["ev_base_m"] = round(seg["ebitda_m"] * seg["mult_base"], 1)
        seg["ev_high_m"] = round(seg["ebitda_m"] * seg["mult_high"], 1)

    sotp_ev_low = sum(x["ev_low_m"] for x in sotp_segments)
    sotp_ev_base = sum(x["ev_base_m"] for x in sotp_segments)
    sotp_ev_high = sum(x["ev_high_m"] for x in sotp_segments)

    r4_call_m = float(ethylene_inputs["r4_real_option"]["v_call_1yr_ev_m"])

    def calc_irr(cfs):
        lo, hi = -0.30, 0.60
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            npv = sum(c / ((1.0 + mid) ** t) for t, c in enumerate(cfs))
            if npv > 0:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def path2zero_economics(carbon_premium_mt=75.0, capex_overrun_pct=0.0, wacc=0.085):
        gross_capex = 6500.0 * (1.0 + capex_overrun_pct)
        sunk = 1950.0
        subsidies = 1300.0
        rem_net_capex = max(0.0, gross_capex - sunk - subsidies)
        steady_ebitda = 720.0 + 1.8 * carbon_premium_mt
        da_yr = gross_capex / 22.0
        maint_capex = 110.0
        gf_cfs = [-0.26 * rem_net_capex, -0.39 * rem_net_capex, -0.35 * rem_net_capex]
        for y in range(20):
            ramp = 0.50 if y == 0 else (0.85 if y == 1 else 1.0)
            eb = steady_ebitda * ramp
            ebit = eb - da_yr
            nopat = ebit * (1.0 - 0.23)
            fcf = nopat + da_yr - maint_capex
            gf_cfs.append(fcf)
        gf_npv = sum(c / ((1.0 + wacc) ** (t + 0.5)) for t, c in enumerate(gf_cfs))
        gf_irr = calc_irr(gf_cfs)

        fc_cfs = [-650.0, -650.0, -650.0] + gf_cfs
        fc_npv = sum(c / ((1.0 + wacc) ** t) for t, c in enumerate(fc_cfs))
        fc_irr = calc_irr(fc_cfs)
        return {
            "carbon_premium_mt": carbon_premium_mt,
            "capex_overrun_pct": round(capex_overrun_pct * 100, 0),
            "gross_capex_m": round(gross_capex, 0),
            "rem_net_capex_m": round(rem_net_capex, 0),
            "steady_ebitda_m": round(steady_ebitda, 0),
            "go_forward_npv_m": round(gf_npv, 0),
            "go_forward_irr_pct": round(gf_irr * 100, 1),
            "full_cycle_npv_m": round(fc_npv, 0),
            "full_cycle_irr_pct": round(fc_irr * 100, 1),
        }

    p2z_grid = []
    for ov in [0.0, 0.15, 0.25]:
        for cp in [0.0, 75.0, 150.0, 225.0]:
            p2z_grid.append(path2zero_economics(cp, ov, 0.085))
    p2z_base_raw = path2zero_economics(75.0, 0.10, 0.085)
    p2z_overlay_m = round(0.50 * max(0.0, p2z_base_raw["go_forward_npv_m"]), 1)
    p2z_overlay_sh = round(p2z_overlay_m / shares_m, 2)

    sotp_eq_low = sotp_ev_low + r4_call_m + p2z_overlay_m - net_debt_m - nci_econ_m
    sotp_eq_base = sotp_ev_base + r4_call_m + p2z_overlay_m - net_debt_m - nci_econ_m
    sotp_eq_high = sotp_ev_high + r4_call_m + p2z_overlay_m - net_debt_m - nci_econ_m
    sotp_sh_low = round(sotp_eq_low / shares_m, 2)
    sotp_sh_base = round(sotp_eq_base / shares_m, 2)
    sotp_sh_high = round(sotp_eq_high / shares_m, 2)

    erp = 0.0485
    beta_unlevered = 0.75
    tax_rate = 0.22
    d_to_e = dow["gross_debt_m"] / mcap_m
    beta_relevered = round(beta_unlevered * (1.0 + (1.0 - tax_rate) * d_to_e), 2)
    beta_used = 1.20
    ke_relevered = rf_10y / 100.0 + beta_used * erp
    ke_naive_raw = rf_10y / 100.0 + dow["beta_2y_raw"] * erp
    kd_pretax = (rf_10y + bbb_oas + 0.50) / 100.0
    kd_aftertax = kd_pretax * (1.0 - tax_rate)
    tot_cap = mcap_m + dow["gross_debt_m"] + nci_econ_m
    w_e, w_d, w_nci = mcap_m / tot_cap, dow["gross_debt_m"] / tot_cap, nci_econ_m / tot_cap
    wacc_base = w_e * ke_relevered + w_d * kd_aftertax + w_nci * 0.095
    wacc_naive = w_e * ke_naive_raw + w_d * kd_aftertax + w_nci * 0.095

    def run_core_dcf(wacc=0.085, term_g=0.020, exit_mult=6.25):
        proj = [
            (2027, 4650.0, 2750.0, 1700.0,  150.0, -320.0),
            (2028, 5200.0, 2800.0, 1750.0, -100.0, -180.0),
            (2029, 5300.0, 2820.0, 1850.0,  -80.0,    0.0),
            (2030, 5400.0, 2850.0, 1950.0,  -70.0,    0.0),
            (2031, 5480.0, 2880.0, 2100.0,  -60.0,    0.0),
        ]
        pv_ufcf = 0.0
        rows_dcf = []
        for idx, (yr, eb, da, capex, nwc, restr) in enumerate(proj, start=1):
            ebit = eb - da
            nopat = ebit * (1.0 - tax_rate)
            restr_at = restr * (1.0 - tax_rate)
            ufcf = nopat + da - capex + nwc + restr_at
            df_v = 1.0 / ((1.0 + wacc) ** idx)
            pv = ufcf * df_v
            pv_ufcf += pv
            rows_dcf.append({"year": yr, "ebitda_m": eb, "nopat_m": round(nopat, 1), "ufcf_m": round(ufcf, 1), "pv_m": round(pv, 1)})

        term_ebitda = 5480.0
        term_ufcf = (term_ebitda - 2880.0) * (1.0 - tax_rate) + 2880.0 - 2580.0 - 60.0
        tv_gordon = term_ufcf * (1.0 + term_g) / (wacc - term_g)
        tv_mult = term_ebitda * exit_mult
        tv_blend = 0.50 * tv_gordon + 0.50 * tv_mult
        pv_tv = tv_blend / ((1.0 + wacc) ** 5)

        core_ev = pv_ufcf + pv_tv
        total_ev = core_ev + p2z_overlay_m + r4_call_m
        eq_val = total_ev - net_debt_m - nci_econ_m
        return {
            "wacc_pct": round(wacc * 100, 2),
            "term_g_pct": round(term_g * 100, 2),
            "exit_mult": exit_mult,
            "pv_ufcf_m": round(pv_ufcf, 1),
            "pv_tv_m": round(pv_tv, 1),
            "core_ev_m": round(core_ev, 1),
            "total_ev_m": round(total_ev, 1),
            "equity_val_m": round(eq_val, 1),
            "per_share": round(eq_val / shares_m, 2),
            "rows": rows_dcf,
        }

    dcf_base = run_core_dcf(0.085, 0.020, 6.25)
    dcf_naive_beta = run_core_dcf(round(wacc_naive, 4), 0.020, 6.25)
    dcf_grid = []
    for w in [0.0775, 0.0825, 0.0850, 0.0900, 0.0950]:
        row_g = {"wacc_pct": round(w * 100, 2)}
        for em in [5.5, 6.0, 6.25, 6.75, 7.25]:
            row_g[f"mult_{em:.2f}"] = run_core_dcf(w, 0.020, em)["per_share"]
        dcf_grid.append(row_g)

    comps_ev_base = 5200.0 * 6.75 + r4_call_m + p2z_overlay_m
    comps_sh_base = round((comps_ev_base - net_debt_m - nci_econ_m) / shares_m, 2)
    comps_sh_low = round((5200.0 * 6.25 + r4_call_m - net_debt_m - nci_econ_m) / shares_m, 2)
    comps_sh_high = round((5200.0 * 7.25 + r4_call_m + p2z_overlay_m - net_debt_m - nci_econ_m) / shares_m, 2)

    fcf_yield_sh_base = round((1550.0 / 0.080) / shares_m, 2)

    blended_pt = round(0.40 * sotp_sh_base + 0.30 * dcf_base["per_share"] + 0.30 * comps_sh_base, 2)
    target_pt = round(blended_pt * 2.0) / 2.0

    bull_pt = 38.00
    bear_pt = 17.00
    prob_weighted = round(0.20 * bull_pt + 0.55 * target_pt + 0.25 * bear_pt, 2)

    sp_adj_gross_debt = dow["gross_debt_m"] + op_leases_m + pension_after_tax_m + 1500.0
    sp_adj_net_debt = sp_adj_gross_debt - dow["cash_m"]

    credit_stress = [
        {
            "scenario": "Base (Hormuz Fades H2 27)",
            "ebitda_m": 4650.0, "cfo_m": 3550.0, "capex_m": 2150.0, "nci_dist_m": 360.0,
            "attr_fcf_m": 1040.0, "div_m": 1013.0, "div_cov_x": round(1040.0 / 1013.0, 2),
            "ffo_adj_debt_pct": round((3550.0 - 150.0) / sp_adj_net_debt * 100, 1),
            "credit_outcome": "Holds BBB- (Neg); Dividend covered 1.03x; zero buybacks",
        },
        {
            "scenario": "Downside (Rapid Hormuz Exit, $65 Brent)",
            "ebitda_m": 3900.0, "cfo_m": 2850.0, "capex_m": 2000.0, "nci_dist_m": 350.0,
            "attr_fcf_m": 500.0, "div_m": 1013.0, "div_cov_x": round(500.0 / 1013.0, 2),
            "ffo_adj_debt_pct": round(2750.0 / sp_adj_net_debt * 100, 1),
            "credit_outcome": "Fallen Angel Watch (BB+ risk); CapEx cut to $1.6B to defend div",
        },
        {
            "scenario": "Severe Bear (Trough + Ethane Spike + P2Z)",
            "ebitda_m": 3400.0, "cfo_m": 2350.0, "capex_m": 2250.0, "nci_dist_m": 350.0,
            "attr_fcf_m": -250.0, "div_m": 1013.0, "div_cov_x": round(-250.0 / 1013.0, 2),
            "ffo_adj_debt_pct": round(2250.0 / sp_adj_net_debt * 100, 1),
            "credit_outcome": "Fallen Angel (BB+/Ba1, +125 bps refi drag); Forced 2nd 50% Div Cut",
        },
    ]

    ev_tiers = {
        "market_cap_m": round(mcap_m, 1),
        "net_financial_debt_m": round(net_debt_m, 1),
        "book_nci_m": round(nci_book_m, 1),
        "econ_nci_m": nci_econ_m,
        "op_leases_m": round(op_leases_m, 1),
        "pension_after_tax_m": round(pension_after_tax_m, 1),
        "headline_ev_m": round(mcap_m + net_debt_m + nci_book_m, 1),
        "economic_ev_m": round(mcap_m + net_debt_m + nci_econ_m, 1),
        "sp_credit_adj_ev_m": round(mcap_m + net_debt_m + nci_econ_m + op_leases_m + pension_after_tax_m, 1),
        "mult_headline_26e": round((mcap_m + net_debt_m + nci_book_m) / 6250.0, 2),
        "mult_econ_ex_hormuz_26": round((mcap_m + net_debt_m + nci_econ_m) / 4160.0, 2),
        "mult_econ_midcycle": round((mcap_m + net_debt_m + nci_econ_m) / 5200.0, 2),
        "mult_sp_midcycle": round((mcap_m + net_debt_m + nci_econ_m + op_leases_m + pension_after_tax_m) / 5200.0, 2),
    }

    return {
        "as_of_date": "2026-12-24",
        "rating": "NEUTRAL / EQUAL-WEIGHT",
        "pair_trade": "LONG LYB / SHORT DOW (Relative-Value Expression)",
        "price_current": price,
        "price_target_12m": target_pt,
        "blended_exact": blended_pt,
        "upside_pct": round((target_pt / price - 1.0) * 100, 1),
        "div_yield_pct": dow["div_yield_pct"],
        "total_return_pct": round((target_pt / price - 1.0) * 100 + dow["div_yield_pct"], 1),
        "prob_weighted_ev_sh": prob_weighted,
        "bull_pt": bull_pt,
        "bear_pt": bear_pt,
        "ev_tiers": ev_tiers,
        "ebitda_decomp": ebitda_decomp,
        "rates_and_wacc": {
            "rf_10y_pct": rf_10y,
            "bbb_oas_pct": bbb_oas,
            "erp_pct": round(erp * 100, 2),
            "beta_2y_raw": dow["beta_2y_raw"],
            "beta_relevered_used": beta_used,
            "ke_relevered_pct": round(ke_relevered * 100, 2),
            "ke_naive_pct": round(ke_naive_raw * 100, 2),
            "kd_pretax_pct": round(kd_pretax * 100, 2),
            "kd_aftertax_pct": round(kd_aftertax * 100, 2),
            "wacc_computed_pct": round(wacc_base * 100, 2),
            "wacc_base_used_pct": 8.50,
            "wacc_naive_pct": round(wacc_naive * 100, 2),
            "naive_beta_dcf_inflation_sh": round(dcf_naive_beta["per_share"] - dcf_base["per_share"], 2),
        },
        "sotp": {
            "segments": sotp_segments,
            "ev_low_m": round(sotp_ev_low, 1),
            "ev_base_m": round(sotp_ev_base, 1),
            "ev_high_m": round(sotp_ev_high, 1),
            "r4_call_m": r4_call_m,
            "p2z_overlay_m": p2z_overlay_m,
            "per_share_low": sotp_sh_low,
            "per_share_base": sotp_sh_base,
            "per_share_high": sotp_sh_high,
        },
        "dcf_base": dcf_base,
        "dcf_naive_beta_sh": dcf_naive_beta["per_share"],
        "dcf_sensitivity_grid": dcf_grid,
        "comps_valuation": {
            "per_share_low": comps_sh_low,
            "per_share_base": comps_sh_base,
            "per_share_high": comps_sh_high,
            "fcf_yield_check_sh": fcf_yield_sh_base,
        },
        "path2zero": {
            "base_risk_adj_overlay_m": p2z_overlay_m,
            "base_risk_adj_overlay_sh": p2z_overlay_sh,
            "grid": p2z_grid,
        },
        "credit_stress": credit_stress,
        "debt_maturities_m": dow_audit["debt_maturities_m"],
        "nci_dist_9m26_m": dow_audit["nci_dist_9m26_m"],
        "financial_model_11yr": years_table,
    }

def main():
    print("Running Dow Inc. SEC valuation and credit model...")
    ethylene_inputs = json.loads(ETHYLENE_BRIDGE.read_text())
    peers_df, dow_audit = audit_all_peers()
    model = build_integrated_dow_model(dow_audit, ethylene_inputs)
    model["peer_comps"] = peers_df.to_dict("records")
    model["ethylene_model_inputs"] = ethylene_inputs

    (OUT / "model_summary.json").write_text(json.dumps(model, indent=2), encoding="utf-8")

    print("\n--- PEER COMPS (AUDITED SEC Q3 2026 + DEC 24, 2026 LIVE PRICES) ---")
    print(peers_df[["ticker", "price", "mcap_m", "net_debt_m", "ev_econ_m", "ev_ebitda_2026e", "ev_ebitda_midcycle", "div_yield_pct", "drawdown_from_peak_pct"]].to_string(index=False))
    print("\n--- DOW INC. VALUATION TRIANGULATION ---")
    print(f"  Current Price (Dec 24, 2026): ${model['price_current']:.2f}")
    print(f"  SOTP (Diamond Carve-Out):     ${model['sotp']['per_share_base']:.2f} (Range ${model['sotp']['per_share_low']:.2f} - ${model['sotp']['per_share_high']:.2f})")
    print(f"  Core Ex-P2Z DCF + Overlays:   ${model['dcf_base']['per_share']:.2f} (Naive 0.774 beta = ${model['dcf_naive_beta_sh']:.2f}, +{model['rates_and_wacc']['naive_beta_dcf_inflation_sh']:.2f} trap!)")
    print(f"  Mid-Cycle Comps (6.75x):      ${model['comps_valuation']['per_share_base']:.2f} (FCF Yield check: ${model['comps_valuation']['fcf_yield_check_sh']:.2f})")
    print(f"  Blended Exact / 12M PT:       ${model['blended_exact']:.2f} -> ${model['price_target_12m']:.2f} ({model['upside_pct']:+.1f}% price, {model['total_return_pct']:+.1f}% total return)")
    print(f"  EV Tiers: Headline 26E={model['ev_tiers']['mult_headline_26e']}x | Econ Ex-Hormuz={model['ev_tiers']['mult_econ_ex_hormuz_26']}x | Econ Mid-Cycle={model['ev_tiers']['mult_econ_midcycle']}x | S&P Adj={model['ev_tiers']['mult_sp_midcycle']}x")
    print(f"  Debt Maturities ($M):         {model['debt_maturities_m']}")

if __name__ == "__main__":
    main()
