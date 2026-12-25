>[!NOTE]
>Read the two linked reports:
>- Global Ethylene Strategy: [ethylene_strategy/report/Global_Ethylene_Supply_Shock_Strategy.pdf](ethylene_strategy/report/Global_Ethylene_Supply_Shock_Strategy.pdf)
>- Dow Inc. (NYSE: DOW) Valuation & Credit: [dow_equity_research/report/Dow_Inc_Equity_Research.pdf](dow_equity_research/report/Dow_Inc_Equity_Research.pdf)

# Global Ethylene Cost-Curve Strategy & Dow Inc. (NYSE: DOW) Valuation

Two linked quantitative models analyzing the **2026 Strait of Hormuz feedstock shock**, global steam-cracker cost-curve mechanics, Chinese coal-to-olefins (CTO) overcapacity, and the resulting equity valuation, credit profile, and relative-value positioning of **Dow Inc. (NYSE: DOW)** as of December 24, 2026.

## Overview & Key Findings
1. **Global Ethylene Cost-Curve & Correlated Risk Model (`ethylene_strategy/`):**
   - Models GPA 2145-16 mass-balanced regional steam-cracker cash costs across USGC ethane ($324/MT C2; $475/MT integrated PE), USGC propane ($1,025/MT C2 on Dec 22 Mont Belvieu propane at $1.13/gal, +51% vs. Q3), Chinese inland CTO ($884/MT PE), NE Asia naphtha ($1,052/MT C2), and NW Europe naphtha ($1,129/MT C2 incl. $52/MT EU ETS carbon surcharge).
   - Freezes a 2015–2025 Engle-Granger ECM-DL pass-through model on December 31, 2025 and validates strictly out-of-sample on 2026 BLS PPIs (**OOS R² = 0.77** for Resin PPI `PCU325211`, **0.86** for Petrochemical PPI `PCU325110`), corroborated by Q1–Q3 2026 SEC 10-Q peer earnings (`DOW`, `LYB`, `WLK` vs. low-ethylene controls `EMN` and Dow `PM&C`).
   - Runs a 10,000-path, 4-regime MECE **Student-*t*₅ copula Monte Carlo** capturing endogenous oil–PMI stagflation ($ho = -0.45$ in R4) and Gaussian tail-risk understatement (**$579M** *t*₅ 95% CVaR vs. **$617M** Gaussian). Exports `ethylene_dow_bridge.json` directly into the Dow valuation model (**$2,360M** Ex-Hormuz P&SP baseline + **$350M** self-help = **$2,710M**; R4 Hormuz priced as a discrete 1-year call option worth **$319.4M / +$0.44/share** at 0x terminal multiple).
2. **Dow Inc. (NYSE: DOW) Equity & Credit Valuation (`dow_equity_research/`):**
   - Audits FY2019–Q3 2026 SEC EDGAR XBRL filings for `DOW, LYB, WLK, EMN, OLN, CE` alongside daily market closes through December 24, 2026 (`DOW` $26.06, -39.0% off its March 31 peak) and live FRED rate/credit benchmarks (`DGS10` 5.02%, BBB OAS 121 bps).
   - Decomposes FY2026E Operating EBITDA ($6.25B) into **$3.46B** trough baseline, **$0.70B** self-help, and **$2.09B** transient Hormuz windfall; marks Macquarie's 49% Diamond Infrastructure stake at its **$3.00B** economic claim ($3.48B total Economic NCI; $232M paid in 9M 2026 NCI distributions).
   - Triangulates a Diamond carve-out SOTP (**$26.10**), re-levered Core Ex-Path2Zero DCF (**$24.60** at $eta = 1.20$, 8.50% WACC), and normalized mid-cycle peer comps (**$26.37**) into a **NEUTRAL ($25.50 PT; +3.2% total return)** rating and a beta-neutral **Long LYB / Short DOW** pair trade (LYB 4.79x vs. DOW 6.87x Economic EV/Mid-Cycle EBITDA, +51 bps dividend carry).

## Data Sources

| Source | Coverage | Use |
|---|---|---|
| FRED / EIA & BLS | Jan 2015 – Dec 22, 2026 | Daily Brent, WTI, Henry Hub, Mont Belvieu propane, FX (`DEXUSEU`, `DEXCHUS`), monthly Petrochemical/Resin PPIs, Housing Starts, Chemicals CAPUTL, and Treasury/OAS yields. |
| SEC EDGAR XBRL (`companyfacts`) | FY2019 – Q3 2026 | Official 10-K/10-Q balance sheets, cash flows, NCI distributions, share counts, and 5-year debt maturities for `DOW, LYB, WLK, EMN, OLN, CE`. |
| Yahoo Finance Daily Closes | 7Y through Dec 24, 2026 | Daily prices and trailing 2Y betas for `DOW, LYB, WLK, EMN, OLN, CE, BASFY, XLB, SPY`. |

## Repo Structure

```text
Ethylene-Project/
  README.md
  requirements.txt
  ethylene_strategy/
    src/
      fetch_data.py
      ethylene_cost_curve_and_mc.py
      generate_charts.py
      build_report.py
    data/
      raw/fred/
      processed/
    charts/
    output/model_summary.json
    report/Global_Ethylene_Supply_Shock_Strategy.pdf
  dow_equity_research/
    src/
      fetch_data.py
      dow_valuation_model.py
      generate_charts.py
      build_report.py
    data/
      raw/{sec_edgar,prices,fred}/
      processed/
    charts/
    output/model_summary.json
    report/Dow_Inc_Equity_Research.pdf
```

## Reproducibility

Run the global ethylene model first so `ethylene_strategy/data/processed/ethylene_dow_bridge.json` is generated before running the Dow Inc. valuation model:

```bash
pip install -r requirements.txt

python ethylene_strategy/src/ethylene_cost_curve_and_mc.py
python ethylene_strategy/src/generate_charts.py
python ethylene_strategy/src/build_report.py

python dow_equity_research/src/dow_valuation_model.py
python dow_equity_research/src/generate_charts.py
python dow_equity_research/src/build_report.py
```

All raw datasets are archived under `data/raw/`, allowing full deterministic reproduction (`seed = 42`) offline.
