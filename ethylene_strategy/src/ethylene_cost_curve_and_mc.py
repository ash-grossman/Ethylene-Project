import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
RAW_FRED = ROOT / "data" / "raw" / "fred"
SEC_DIR = ROOT.parent / "dow_equity_research" / "data" / "raw" / "sec_edgar"
PROC_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "output"
PROC_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

GAL_PER_MT_ETHANE = 742.3
HHV_ETHANE_MMBTU_GAL = 0.0665
ALPHA_ETHANE = 1.27
CONV_USGC_C2 = 155.0
POLY_USGC_PE = 145.0

GAL_PER_MT_PROPANE = 521.0
ALPHA_PROPANE = 2.38

BBL_PER_MT_NAPHTHA = 8.90
ALPHA_NAPHTHA_GROSS = 3.15
CONV_ASIA_C2 = 185.0
POLY_ASIA_PE = 140.0
CONV_NWE_EX_CARBON = 225.0
EU_ETS_NET_CO2_MT = 0.65
EU_ETS_EUR_PER_MT = 75.0

def load_fred(series_id: str) -> pd.Series:
    df = pd.read_csv(RAW_FRED / f"{series_id}.csv")
    df.columns = ["date", "val"]
    df["date"] = pd.to_datetime(df["date"])
    df["val"] = pd.to_numeric(df["val"], errors="coerce")
    return df.dropna().set_index("date")["val"].sort_index()

def ethane_price_gal(hh_mmbtu, propane_gal=0.75):
    delta_frac = 0.060 + 0.14 * np.maximum(0.0, propane_gal - 0.90)
    return HHV_ETHANE_MMBTU_GAL * hh_mmbtu + delta_frac

def usgc_ethane_costs(hh_mmbtu, brent_bbl, propane_gal=0.75):
    p_eth_gal = ethane_price_gal(hh_mmbtu, propane_gal)
    p_eth_mt = GAL_PER_MT_ETHANE * p_eth_gal
    p_naph_ref = np.maximum(250.0, BBL_PER_MT_NAPHTHA * (brent_bbl - 6.0))
    coprod_credit = (0.03 * 1.30 + 0.025 * 1.40 + 0.02 * 1.15) * p_naph_ref + 4.5 * hh_mmbtu
    c_c2 = ALPHA_ETHANE * p_eth_mt - coprod_credit + CONV_USGC_C2
    c_pe = 1.02 * c_c2 + POLY_USGC_PE
    return {
        "p_eth_gal": p_eth_gal,
        "p_eth_mt": p_eth_mt,
        "coprod_credit": coprod_credit,
        "c_c2": c_c2,
        "c_pe": c_pe,
    }

def usgc_propane_cracker_c2(propane_gal, brent_bbl, hh_mmbtu):
    p_prop_mt = GAL_PER_MT_PROPANE * propane_gal
    p_naph_ref = np.maximum(250.0, BBL_PER_MT_NAPHTHA * (brent_bbl - 6.0))
    coprod = (0.38 * 1.32 + 0.08 * 1.40 + 0.06 * 1.15) * p_naph_ref + 6.5 * hh_mmbtu
    return ALPHA_PROPANE * p_prop_mt - coprod + 170.0

def naphtha_cracker_costs(brent_bbl, naph_crack_bbl=-6.0, psi_coprod=1.0, region="asia", eur_usd=1.07):
    p_naph = np.maximum(250.0, BBL_PER_MT_NAPHTHA * (brent_bbl + naph_crack_bbl))
    gamma_coprod = 1.053 * psi_coprod + 0.991
    net_mult = ALPHA_NAPHTHA_GROSS - gamma_coprod
    if region == "asia":
        c_c2 = net_mult * p_naph + CONV_ASIA_C2
        c_pe = 1.02 * c_c2 + POLY_ASIA_PE
        carbon_drag = 0.0
    else:
        carbon_drag = EU_ETS_NET_CO2_MT * EU_ETS_EUR_PER_MT * eur_usd
        c_c2 = net_mult * p_naph + CONV_NWE_EX_CARBON + carbon_drag
        c_pe = 1.02 * c_c2 + 165.0
    return {
        "p_naph_mt": p_naph,
        "net_mult": net_mult,
        "carbon_drag": carbon_drag,
        "c_c2": c_c2,
        "c_pe": c_pe,
    }

def china_cto_pe_cost(brent_bbl, regime_r4=False):
    if np.isscalar(regime_r4):
        return 875.0 * (brent_bbl / 78.0) ** 0.165 if regime_r4 else 875.0 * (np.maximum(brent_bbl, 50.0) / 78.0) ** 0.06
    return np.where(regime_r4, 875.0 * (brent_bbl / 78.0) ** 0.165, 875.0 * (np.maximum(brent_bbl, 50.0) / 78.0) ** 0.06)

def build_historical_panel():
    brent_d = load_fred("DCOILBRENTEU")
    wti_d = load_fred("DCOILWTICO")
    hh_d = load_fred("DHHNGSP")
    prop_d = load_fred("DPROPANEMBTX")
    fx_eu_d = load_fred("DEXUSEU")
    fx_cn_d = load_fred("DEXCHUS")

    daily = pd.concat(
        [
            brent_d.rename("brent"),
            wti_d.rename("wti"),
            hh_d.rename("hh"),
            prop_d.rename("propane"),
            fx_eu_d.rename("eurusd"),
            fx_cn_d.rename("usdcny"),
        ],
        axis=1,
    ).ffill().loc["2015-01-01":].dropna()

    daily["brent_hh_ratio"] = daily["brent"] / daily["hh"]
    daily["brent_wti_spread"] = daily["brent"] - daily["wti"]

    us_eth = usgc_ethane_costs(daily["hh"], daily["brent"], daily["propane"])
    daily["p_eth_gal"] = us_eth["p_eth_gal"]
    daily["c_usgc_c2"] = us_eth["c_c2"]
    daily["c_usgc_pe"] = us_eth["c_pe"]
    daily["c_usgc_prop_c2"] = usgc_propane_cracker_c2(daily["propane"], daily["brent"], daily["hh"])

    asia_base = naphtha_cracker_costs(daily["brent"], naph_crack_bbl=-6.0, region="asia")
    nwe_base = naphtha_cracker_costs(daily["brent"], naph_crack_bbl=-7.0, region="nwe", eur_usd=daily["eurusd"])
    daily["p_naph_asia_base"] = asia_base["p_naph_mt"]
    daily["c_asia_c2_base"] = asia_base["c_c2"]
    daily["c_asia_pe_base"] = asia_base["c_pe"]
    daily["c_nwe_c2_base"] = nwe_base["c_c2"]
    daily["c_nwe_pe_base"] = nwe_base["c_pe"]
    daily["c_cto_pe"] = china_cto_pe_cost(daily["brent"], regime_r4=False)
    daily["usgc_asia_cost_adv_c2"] = daily["c_asia_c2_base"] - daily["c_usgc_c2"]
    daily["usgc_asia_cost_adv_pe"] = daily["c_asia_pe_base"] - daily["c_usgc_pe"]

    monthly = daily.resample("MS").mean()
    for sid, col in [
        ("PCU325110325110", "ppi_petchem"),
        ("PCU325211325211", "ppi_resin"),
        ("WPU066", "ppi_wpu066"),
        ("HOUST", "houst"),
        ("CAPUTLG325S", "caputl_chem"),
        ("IPG325S", "ip_chem"),
        ("IPG3252S", "ip_resin"),
        ("IPMAN", "ip_man"),
    ]:
        s = load_fred(sid)
        s.index = s.index.to_period("M").to_timestamp()
        monthly[col] = s

    daily.to_csv(PROC_DIR / "daily_feedstock_cost_curve.csv")
    monthly.to_csv(PROC_DIR / "monthly_ethylene_panel.csv")
    return daily, monthly

def run_oos_ppi_validation(monthly: pd.DataFrame):
    df = monthly.loc["2015-01-01":"2026-11-01"].copy()
    df = df.dropna(subset=["ppi_petchem", "ppi_resin", "c_asia_pe_base", "c_usgc_pe", "caputl_chem", "houst"])

    results = {}
    for target_col, label in [("ppi_resin", "BLS Plastics & Resin Mfg PPI (PCU325211)"),
                              ("ppi_petchem", "BLS Petrochemical Mfg PPI (PCU325110)")]:
        sub = df.copy()
        sub["y"] = np.log(sub[target_col])
        sub["ln_ca"] = np.log(sub["c_asia_pe_base"])
        sub["ln_cu"] = np.log(sub["c_usgc_pe"])
        sub["ln_h"] = np.log(sub["houst"])

        train_mask = sub.index <= "2025-12-01"
        test_mask = sub.index >= "2026-01-01"

        X_lr_tr = sm.add_constant(sub.loc[train_mask, ["ln_ca", "ln_cu", "caputl_chem"]])
        lr_mod = sm.OLS(sub.loc[train_mask, "y"], X_lr_tr).fit(cov_type="HAC", cov_kwds={"maxlags": 6})
        sub["ect"] = sub["y"] - (
            lr_mod.params["const"]
            + lr_mod.params["ln_ca"] * sub["ln_ca"]
            + lr_mod.params["ln_cu"] * sub["ln_cu"]
            + lr_mod.params["caputl_chem"] * sub["caputl_chem"]
        )

        sub["dy"] = sub["y"].diff()
        sub["dca0"] = sub["ln_ca"].diff()
        sub["dca1"] = sub["dca0"].shift(1)
        sub["dca2"] = sub["dca0"].shift(2)
        sub["dcu0"] = sub["ln_cu"].diff()
        sub["dcu1"] = sub["dcu0"].shift(1)
        sub["dcap"] = sub["caputl_chem"].diff()
        sub["dh"] = sub["ln_h"].diff()
        sub["ect_l1"] = sub["ect"].shift(1)

        feats = ["dca0", "dca1", "dca2", "dcu0", "dcu1", "dcap", "dh", "ect_l1"]
        tr = sub.loc[train_mask].dropna(subset=["dy"] + feats)
        ecm = sm.OLS(tr["dy"], sm.add_constant(tr[feats])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

        test_dates = sub.loc[test_mask].index
        y_prev = float(sub.loc["2025-12-01", "y"])
        oos_rows = []
        for dt in test_dates:
            row = sub.loc[dt]
            prev_dt = dt - pd.DateOffset(months=1)
            prev_row = sub.loc[prev_dt]
            ect_prev = y_prev - (
                lr_mod.params["const"]
                + lr_mod.params["ln_ca"] * prev_row["ln_ca"]
                + lr_mod.params["ln_cu"] * prev_row["ln_cu"]
                + lr_mod.params["caputl_chem"] * prev_row["caputl_chem"]
            )
            dy_hat = (
                ecm.params["const"]
                + ecm.params["dca0"] * row["dca0"]
                + ecm.params["dca1"] * row["dca1"]
                + ecm.params["dca2"] * row["dca2"]
                + ecm.params["dcu0"] * row["dcu0"]
                + ecm.params["dcu1"] * row["dcu1"]
                + ecm.params["dcap"] * row["dcap"]
                + ecm.params["dh"] * row["dh"]
                + ecm.params["ect_l1"] * ect_prev
            )
            y_hat = y_prev + dy_hat
            actual_lvl = float(row[target_col])
            pred_lvl = float(np.exp(y_hat))
            oos_rows.append(
                {
                    "date": str(dt.date()),
                    "actual": round(actual_lvl, 2),
                    "predicted_oos": round(pred_lvl, 2),
                    "residual_pct": round((actual_lvl / pred_lvl - 1.0) * 100.0, 2),
                }
            )
            y_prev = y_hat

        oos_df = pd.DataFrame(oos_rows)
        base_lvl = float(sub.loc["2025-12-01", target_col])
        sse_mod = float(((oos_df["actual"] - oos_df["predicted_oos"]) ** 2).sum())
        sse_rw = float(((oos_df["actual"] - base_lvl) ** 2).sum())
        rmse_pct = float(np.sqrt(np.mean(oos_df["residual_pct"] ** 2)))
        corr_oos = float(np.corrcoef(oos_df["actual"], oos_df["predicted_oos"])[0, 1])

        results[target_col] = {
            "label": label,
            "n_train": int(len(tr)),
            "lr_params": {k: round(float(v), 4) for k, v in lr_mod.params.items()},
            "lr_pvals": {k: round(float(v), 4) for k, v in lr_mod.pvalues.items()},
            "lr_r2": round(float(lr_mod.rsquared), 4),
            "ecm_params": {k: round(float(v), 4) for k, v in ecm.params.items()},
            "ecm_pvals": {k: round(float(v), 4) for k, v in ecm.pvalues.items()},
            "ecm_r2": round(float(ecm.rsquared), 4),
            "oos_r2_vs_rw": round(1.0 - sse_mod / sse_rw, 4),
            "oos_corr": round(corr_oos, 4),
            "oos_rmse_pct": round(rmse_pct, 2),
            "oos_series": oos_rows,
        }
    return results

def extract_2026_peer_validation():
    def get_q_opinc(ticker, cik):
        d = json.loads((SEC_DIR / f"{ticker}_CIK{cik}_companyfacts.json").read_text())
        us = d["facts"]["us-gaap"]
        for tag in ["OperatingIncomeLoss", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"]:
            if tag not in us:
                continue
            rows = [
                x for x in us[tag]["units"]["USD"]
                if x.get("form") in ("10-Q", "10-K") and x.get("start") and x.get("end", "") >= "2026-03-01"
            ]
            out = {}
            for r in rows:
                days = (pd.Timestamp(r["end"]) - pd.Timestamp(r["start"])).days
                if 75 <= days <= 105:
                    q = pd.Timestamp(r["end"]).to_period("Q")
                    k = str(q)
                    if k not in out or r.get("filed", "") > out[k]["filed"]:
                        out[k] = {"val_m": round(r["val"] / 1e6, 1), "filed": r.get("filed", ""), "tag": tag}
            if len(out) >= 3:
                return {k: v["val_m"] for k, v in sorted(out.items())}
        return {}

    peers_q = {
        "LYB_OpInc": get_q_opinc("LYB", "0001489393"),
        "WLK_OpInc": get_q_opinc("WLK", "0001262823"),
        "EMN_OpInc": get_q_opinc("EMN", "0000915389"),
        "OLN_OpInc": get_q_opinc("OLN", "0000074303"),
    }
    peers_q["DOW_PSP_EBIT"] = {"2026Q1": 208.0, "2026Q2": 1278.0, "2026Q3": 585.0}
    peers_q["DOW_PMC_EBIT_Control"] = {"2026Q1": 117.0, "2026Q2": 133.0, "2026Q3": 154.0}
    return peers_q

def run_copula_mc(copula_type="t5", n_sims=10000, seed=SEED):
    rng = np.random.default_rng(seed)
    nu = 5.0

    regimes = [
        {
            "id": "R1",
            "name": "Imperfect Normalization & Overcapacity Grind (Base)",
            "prob": 0.45,
            "brent_mean": 78.0, "brent_sd": 10.0,
            "naph_crack": -6.0, "naph_crack_sd": 2.0,
            "hh_mean": 3.25, "hh_sd": 0.55,
            "prop_mean": 0.80, "prop_sd": 0.12,
            "pmi_mean": 49.8, "pmi_sd": 1.6,
            "k_net_mean": 7.5, "k_net_sd": 1.5,
            "k_curt": 0.5,
            "rho_brent_pmi": 0.25,
            "rho_brent_hh": 0.15,
            "is_r4": False,
        },
        {
            "id": "R2",
            "name": "Full Hormuz Unwind & Deflationary Glut (Bear)",
            "prob": 0.25,
            "brent_mean": 62.0, "brent_sd": 8.0,
            "naph_crack": -9.0, "naph_crack_sd": 2.0,
            "hh_mean": 3.60, "hh_sd": 0.65,
            "prop_mean": 0.68, "prop_sd": 0.10,
            "pmi_mean": 47.5, "pmi_sd": 1.8,
            "k_net_mean": 9.0, "k_net_sd": 1.5,
            "k_curt": 0.0,
            "rho_brent_pmi": 0.15,
            "rho_brent_hh": 0.15,
            "is_r4": False,
        },
        {
            "id": "R3",
            "name": "Cyclical Rebalancing & Anti-Involution Bite (Bull)",
            "prob": 0.15,
            "brent_mean": 82.0, "brent_sd": 9.0,
            "naph_crack": -4.0, "naph_crack_sd": 2.0,
            "hh_mean": 3.15, "hh_sd": 0.50,
            "prop_mean": 0.84, "prop_sd": 0.12,
            "pmi_mean": 52.5, "pmi_sd": 1.5,
            "k_net_mean": 2.2, "k_net_sd": 1.4,
            "k_curt": 0.0,
            "rho_brent_pmi": 0.25,
            "rho_brent_hh": 0.15,
            "is_r4": False,
        },
        {
            "id": "R4",
            "name": "Hormuz Relapse & Stagflation Shock (Tail)",
            "prob": 0.15,
            "brent_mean": 122.0, "brent_sd": 18.0,
            "naph_crack": 12.0, "naph_crack_sd": 5.0,
            "hh_mean": 2.85, "hh_sd": 0.50,
            "prop_mean": 1.22, "prop_sd": 0.20,
            "pmi_mean": 46.8, "pmi_sd": 2.1,
            "k_net_mean": 5.5, "k_net_sd": 1.6,
            "k_curt": 10.0,
            "rho_brent_pmi": -0.45,
            "rho_brent_hh": -0.10,
            "is_r4": True,
        },
    ]

    probs = np.array([r["prob"] for r in regimes])
    assert abs(probs.sum() - 1.0) < 1e-12
    regime_idx = rng.choice(len(regimes), size=n_sims, p=probs)

    brent = np.zeros(n_sims)
    hh = np.zeros(n_sims)
    propane = np.zeros(n_sims)
    pmi = np.zeros(n_sims)
    k_net = np.zeros(n_sims)
    eta_basis = np.zeros(n_sims)
    naph_crack = np.zeros(n_sims)
    k_curt = np.zeros(n_sims)
    is_r4 = np.zeros(n_sims, dtype=bool)
    min_eigs = {}

    for r_i, cfg in enumerate(regimes):
        mask = regime_idx == r_i
        m = int(mask.sum())
        if m == 0:
            continue
        rho_bp = cfg["rho_brent_pmi"]
        rho_bh = cfg["rho_brent_hh"]
        Sigma = np.array([
            [1.00,   rho_bh, rho_bp, -0.35,  0.15],
            [rho_bh, 1.00,   0.10,    0.00,  0.00],
            [rho_bp, 0.10,   1.00,    0.25,  0.30],
            [-0.35,  0.00,   0.25,    1.00, -0.20],
            [0.15,   0.00,   0.30,   -0.20,  1.00],
        ])
        eigs = np.linalg.eigvalsh(Sigma)
        min_eigs[cfg["id"]] = round(float(eigs.min()), 4)
        assert eigs.min() > 0.30, f"Correlation matrix min eig {eigs.min()} <= 0.30!"

        L = np.linalg.cholesky(Sigma)
        Z = rng.standard_normal((m, 5)) @ L.T
        if copula_type == "t5":
            W = rng.chisquare(df=nu, size=(m, 1)) / nu
            T_vec = Z / np.sqrt(W)
            U = stats.t.cdf(T_vec, df=nu)
        else:
            U = stats.norm.cdf(Z)
        U = np.clip(U, 1e-6, 1.0 - 1e-6)

        def inv_lognorm(u, mean, sd):
            s2 = np.log(1.0 + (sd / mean) ** 2)
            mu = np.log(mean) - 0.5 * s2
            return stats.lognorm.ppf(u, s=np.sqrt(s2), scale=np.exp(mu))

        b_draw = inv_lognorm(U[:, 0], cfg["brent_mean"], cfg["brent_sd"])
        h_draw = inv_lognorm(U[:, 1], cfg["hh_mean"], cfg["hh_sd"])
        z_prop = 0.65 * stats.norm.ppf(U[:, 0]) + np.sqrt(1 - 0.65**2) * rng.standard_normal(m)
        p_draw = np.clip(cfg["prop_mean"] + cfg["prop_sd"] * z_prop, 0.35, 2.20)
        scale_t6 = np.sqrt((6.0 - 2.0) / 6.0)
        pmi_draw = cfg["pmi_mean"] + cfg["pmi_sd"] * scale_t6 * stats.t.ppf(U[:, 2], df=6)
        basis_draw = 45.0 * scale_t6 * stats.t.ppf(U[:, 4], df=6)
        k_draw = np.clip(cfg["k_net_mean"] + cfg["k_net_sd"] * stats.norm.ppf(U[:, 3]), -2.0, 14.0)
        crack_draw = cfg["naph_crack"] + cfg["naph_crack_sd"] * (
            0.55 * stats.norm.ppf(U[:, 0]) + np.sqrt(1 - 0.55**2) * rng.standard_normal(m)
        )

        brent[mask] = b_draw
        hh[mask] = h_draw
        propane[mask] = p_draw
        pmi[mask] = pmi_draw
        k_net[mask] = k_draw
        eta_basis[mask] = basis_draw
        naph_crack[mask] = crack_draw
        k_curt[mask] = cfg["k_curt"]
        is_r4[mask] = cfg["is_r4"]

    Q_2026 = 193.0
    K_2026 = 241.0
    g_dem = np.clip(0.027 + 0.0055 * (pmi - 50.0), -0.025, 0.065)
    util_global = (Q_2026 * (1.0 + g_dem)) / (K_2026 + k_net - k_curt)
    util_pct = util_global * 100.0

    us_c = usgc_ethane_costs(hh, brent, propane)
    psi_coprod = np.clip(1.0 + 0.02 * (pmi - 50.0), 0.88, 1.10)
    asia_c = naphtha_cracker_costs(brent, naph_crack_bbl=naph_crack, psi_coprod=psi_coprod, region="asia")
    nwe_c = naphtha_cracker_costs(brent, naph_crack_bbl=naph_crack - 1.5, psi_coprod=psi_coprod, region="nwe", eur_usd=1.07)
    cto_pe = china_cto_pe_cost(brent, regime_r4=is_r4)

    w_u = 1.0 / (1.0 + np.exp(-0.45 * (util_pct - 83.0)))
    scarcity_flyup = 180.0 * (np.maximum(0.0, util_pct - 85.0) ** 1.5)
    w_eff = np.where(is_r4, np.maximum(w_u, 0.72), w_u)
    p_asia_pe = (
        w_eff * asia_c["c_pe"]
        + (1.0 - w_eff) * np.minimum(asia_c["c_pe"], cto_pe + 45.0)
        + scarcity_flyup
        + eta_basis
    )

    freight_us_asia = 95.0 + 0.75 * np.maximum(0.0, brent - 70.0) + np.where(is_r4, 85.0, 0.0)
    p_us_export = p_asia_pe - freight_us_asia
    p_us_dom = p_us_export + 155.0 + 10.0 * (pmi - 50.0)
    p_us_blended = 0.60 * p_us_dom + 0.40 * p_us_export

    m_usgc_pe = p_us_blended - us_c["c_pe"]
    p_nwe_pe = p_asia_pe + 55.0
    m_nwe_pe = p_nwe_pe - nwe_c["c_pe"]

    M_USGC_ANCHOR = 510.0
    M_NWE_ANCHOR = -125.0
    U_ANCHOR = 80.0
    ALPHA_PSP_ANCHOR = 2950.0
    eps_op = rng.normal(0.0, 140.0, size=n_sims)

    dow_psp_ebitda = (
        ALPHA_PSP_ANCHOR
        + 6.2 * (m_usgc_pe - M_USGC_ANCHOR)
        + 1.4 * (m_nwe_pe - M_NWE_ANCHOR)
        + 145.0 * (util_pct - U_ANCHOR)
        + eps_op
    )

    sim_df = pd.DataFrame({
        "regime_idx": regime_idx,
        "regime": [regimes[i]["id"] for i in regime_idx],
        "brent": brent,
        "hh": hh,
        "propane": propane,
        "p_eth_gal": us_c["p_eth_gal"],
        "pmi": pmi,
        "k_net": k_net,
        "util_pct": util_pct,
        "c_usgc_pe": us_c["c_pe"],
        "c_asia_pe": asia_c["c_pe"],
        "c_nwe_pe": nwe_c["c_pe"],
        "c_cto_pe": cto_pe,
        "p_asia_pe": p_asia_pe,
        "p_us_blended": p_us_blended,
        "m_usgc_pe": m_usgc_pe,
        "m_nwe_pe": m_nwe_pe,
        "dow_psp_ebitda": dow_psp_ebitda,
    })

    def summarize(arr):
        p05 = float(np.percentile(arr, 5))
        cvar05 = float(arr[arr <= p05].mean())
        return {
            "mean": round(float(np.mean(arr)), 1),
            "median": round(float(np.median(arr)), 1),
            "sd": round(float(np.std(arr)), 1),
            "p05_var95": round(p05, 1),
            "cvar95": round(cvar05, 1),
            "p10": round(float(np.percentile(arr, 10)), 1),
            "p25": round(float(np.percentile(arr, 25)), 1),
            "p75": round(float(np.percentile(arr, 75)), 1),
            "p90": round(float(np.percentile(arr, 90)), 1),
            "p95": round(float(np.percentile(arr, 95)), 1),
        }

    ex_mask = ~is_r4
    r4_mask = is_r4

    e_ebitda_all = float(dow_psp_ebitda.mean())
    e_ebitda_ex = float(dow_psp_ebitda[ex_mask].mean())
    e_ebitda_r4 = float(dow_psp_ebitda[r4_mask].mean())

    delta_ebitda_r4 = e_ebitda_r4 - e_ebitda_ex
    v_call_total_m = 0.15 * delta_ebitda_r4 * (1.0 - 0.22) * 0.90 / (1.0 + 0.085)
    v_call_per_share = v_call_total_m / 723.881907

    regime_table = []
    for cfg in regimes:
        sub = sim_df[sim_df["regime"] == cfg["id"]]
        regime_table.append({
            "id": cfg["id"],
            "name": cfg["name"],
            "prob_pct": round(cfg["prob"] * 100.0, 1),
            "brent_mean": round(float(sub["brent"].mean()), 1),
            "hh_mean": round(float(sub["hh"].mean()), 2),
            "p_eth_cpg": round(float(sub["p_eth_gal"].mean() * 100.0), 1),
            "pmi_mean": round(float(sub["pmi"].mean()), 1),
            "util_pct": round(float(sub["util_pct"].mean()), 1),
            "m_usgc_pe": round(float(sub["m_usgc_pe"].mean()), 1),
            "m_nwe_pe": round(float(sub["m_nwe_pe"].mean()), 1),
            "dow_psp_ebitda_m": round(float(sub["dow_psp_ebitda"].mean()), 0),
        })

    pe_pct_chg = (sim_df["p_us_blended"] / 1035.0 - 1.0) * 100.0

    out = {
        "copula": copula_type,
        "n_sims": n_sims,
        "min_eigenvalues": min_eigs,
        "regime_summary": regime_table,
        "usgc_pe_margin_mt": summarize(sim_df["m_usgc_pe"].values),
        "pe_price_chg_pct": summarize(pe_pct_chg.values),
        "prob_pe_positive_pct": round(float((pe_pct_chg > 0).mean() * 100.0), 1),
        "global_util_pct": summarize(sim_df["util_pct"].values),
        "dow_psp_ebitda_all_m": summarize(dow_psp_ebitda),
        "dow_psp_ebitda_ex_hormuz_m": summarize(dow_psp_ebitda[ex_mask]),
        "dow_psp_ebitda_r4_m": summarize(dow_psp_ebitda[r4_mask]),
        "prob_psp_below_2500m_pct": round(float((dow_psp_ebitda < 2500.0).mean() * 100.0), 1),
        "r4_real_option": {
            "e_psp_ebitda_ex_hormuz_m": round(e_ebitda_ex, 1),
            "e_psp_ebitda_r4_m": round(e_ebitda_r4, 1),
            "delta_ebitda_r4_m": round(delta_ebitda_r4, 1),
            "pi_r4": 0.15,
            "v_call_1yr_ev_m": round(v_call_total_m, 1),
            "v_call_1yr_per_share": round(v_call_per_share, 2),
        },
        "bridge_equations": {
            "beta_usgc_margin_m_per_mt": 6.2,
            "beta_nwe_margin_m_per_mt": 1.4,
            "beta_util_m_per_100bps": 145.0,
            "oil_shock_50mt_usgc_minus30_eu_m": 6.2 * 50.0 + 1.4 * (-30.0),
            "demand_recovery_50mt_both_150bps_u_m": 6.2 * 50.0 + 1.4 * 50.0 + 145.0 * 1.5,
        },
    }
    return out, sim_df

def main():
    print("Running global ethylene cost-curve and Student-t5 Monte Carlo model...")
    daily, monthly = build_historical_panel()
    oos_ppi = run_oos_ppi_validation(monthly)
    peers_2026 = extract_2026_peer_validation()

    mc_t5, sim_t5 = run_copula_mc("t5", n_sims=10000, seed=SEED)
    mc_gauss, _ = run_copula_mc("gaussian", n_sims=10000, seed=SEED)
    sim_t5.to_csv(PROC_DIR / "mc_10000_paths_t5.csv", index=False)

    dec22 = daily.iloc[-1]
    q_avgs = daily.loc["2025-10-01":].resample("QE").mean()

    dec_us = usgc_ethane_costs(float(dec22["hh"]), float(dec22["brent"]), float(dec22["propane"]))
    dec_asia = naphtha_cracker_costs(float(dec22["brent"]), naph_crack_bbl=-5.0, region="asia")
    dec_nwe = naphtha_cracker_costs(float(dec22["brent"]), naph_crack_bbl=-6.5, region="nwe", eur_usd=float(dec22["eurusd"]))
    dec_prop_c2 = float(usgc_propane_cracker_c2(float(dec22["propane"]), float(dec22["brent"]), float(dec22["hh"])))

    spot_snapshot = {
        "as_of_date": str(daily.index[-1].date()),
        "brent_bbl": round(float(dec22["brent"]), 2),
        "wti_bbl": round(float(dec22["wti"]), 2),
        "hh_mmbtu": round(float(dec22["hh"]), 2),
        "brent_hh_ratio": round(float(dec22["brent"] / dec22["hh"]), 1),
        "propane_gal": round(float(dec22["propane"]), 3),
        "eurusd": round(float(dec22["eurusd"]), 4),
        "usdcny": round(float(dec22["usdcny"]), 4),
        "implied_ethane_cpg_convex": round(float(dec_us["p_eth_gal"] * 100.0), 1),
        "usgc_ethane_c2_mt": round(float(dec_us["c_c2"]), 1),
        "usgc_ethane_pe_mt": round(float(dec_us["c_pe"]), 1),
        "usgc_propane_c2_mt": round(dec_prop_c2, 1),
        "asia_naphtha_c2_mt": round(float(dec_asia["c_c2"]), 1),
        "asia_naphtha_pe_mt": round(float(dec_asia["c_pe"]), 1),
        "nwe_naphtha_c2_mt": round(float(dec_nwe["c_c2"]), 1),
        "nwe_ets_carbon_drag_mt": round(float(dec_nwe["carbon_drag"]), 1),
        "china_cto_pe_mt": round(float(china_cto_pe_cost(float(dec22["brent"]), False)), 1),
        "usgc_vs_asia_c2_adv_mt": round(float(dec_asia["c_c2"] - dec_us["c_c2"]), 1),
        "brent_2026_peak_bbl": round(float(daily.loc["2026-01-01":, "brent"].max()), 2),
        "brent_2026_peak_date": str(daily.loc["2026-01-01":, "brent"].idxmax().date()),
    }

    psp_self_help_2027_m = 350.0
    bridge = {
        "spot_feedstock_deck_dec22_2026": spot_snapshot,
        "psp_2027_self_help_increment_m": psp_self_help_2027_m,
        "dow_psp_mc_t5_2027_pure_commodity": mc_t5["dow_psp_ebitda_all_m"],
        "dow_psp_mc_t5_2027_incl_self_help_mean_m": round(mc_t5["dow_psp_ebitda_all_m"]["mean"] + psp_self_help_2027_m, 1),
        "dow_psp_ex_hormuz_normalized_pure": mc_t5["dow_psp_ebitda_ex_hormuz_m"],
        "dow_psp_ex_hormuz_2027_incl_self_help_m": round(mc_t5["dow_psp_ebitda_ex_hormuz_m"]["mean"] + psp_self_help_2027_m, 1),
        "dow_psp_r4_tail": mc_t5["dow_psp_ebitda_r4_m"],
        "r4_real_option": mc_t5["r4_real_option"],
        "bridge_equations": mc_t5["bridge_equations"],
        "regime_summary": mc_t5["regime_summary"],
    }
    (PROC_DIR / "ethylene_dow_bridge.json").write_text(json.dumps(bridge, indent=2), encoding="utf-8")

    full_summary = {
        "spot_snapshot": spot_snapshot,
        "oos_ppi_validation": oos_ppi,
        "peers_2026_validation": peers_2026,
        "mc_student_t5": mc_t5,
        "mc_gaussian_comparison": {
            "usgc_pe_margin_mt": mc_gauss["usgc_pe_margin_mt"],
            "dow_psp_ebitda_all_m": mc_gauss["dow_psp_ebitda_all_m"],
            "prob_psp_below_2500m_pct": mc_gauss["prob_psp_below_2500m_pct"],
        },
        "quarterly_macro_25_26": q_avgs[["brent", "hh", "propane", "c_usgc_pe", "c_asia_pe_base", "usgc_asia_cost_adv_pe"]].round(2).reset_index().assign(date=lambda d: d["date"].dt.to_period("Q").astype(str)).to_dict("records"),
    }
    (OUT_DIR / "model_summary.json").write_text(json.dumps(full_summary, indent=2), encoding="utf-8")

    print("\n--- SPOT SNAPSHOT (Dec 22, 2026) ---")
    print(json.dumps(spot_snapshot, indent=2))
    print("\n--- OOS PPI VALIDATION (2015-2025 Frozen -> 2026 OOS) ---")
    for k, v in oos_ppi.items():
        print(f"  {k}: OOS R2={v['oos_r2_vs_rw']}, Corr={v['oos_corr']}, RMSE={v['oos_rmse_pct']}%")
    print("\n--- 2026 PEER VALIDATION (SEC XBRL $M) ---")
    print(json.dumps(peers_2026, indent=2))
    print("\n--- STUDENT-t5 vs GAUSSIAN COPULA (10,000 PATHS) ---")
    print("  t5 Dow P&SP EBITDA ($M):", mc_t5["dow_psp_ebitda_all_m"])
    print("  Gauss Dow P&SP EBITDA ($M):", mc_gauss["dow_psp_ebitda_all_m"])
    print("  t5 Ex-Hormuz P&SP EBITDA ($M):", mc_t5["dow_psp_ebitda_ex_hormuz_m"])
    print("  R4 1-Yr Real Option:", mc_t5["r4_real_option"])
    print("  Regime Summary:")
    for row in mc_t5["regime_summary"]:
        print("   ", row)

if __name__ == "__main__":
    main()
