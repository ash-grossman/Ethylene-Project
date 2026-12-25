import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
PX_DIR = ROOT / "data" / "raw" / "prices"
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

NAVY = "#0F2942"
BLUE = "#1D5B96"
TEAL = "#1C7C7D"
CRIMSON = "#B83227"
AMBER = "#C97A16"
SLATE = "#52606D"
GRID = "#E2E8F0"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "axes.facecolor": "white",
    "figure.facecolor": "white",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "text.color": "#0F172A",
    "text.parse_math": False,
})

m = json.loads((OUT / "model_summary.json").read_text())

def style_ax(ax, title="", ylabel=""):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, fontsize=10.2, fontweight="bold", color=NAVY, loc="left", pad=8)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.8, fontweight="bold", color=SLATE)
    ax.tick_params(labelsize=8.3)

def make_fig1():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.5), gridspec_kw={"width_ratios": [1.35, 1.0]})
    for sym, col, lw, lbl in [("DOW", NAVY, 2.3, "DOW ($26.06)"), ("LYB", BLUE, 1.8, "LYB ($47.13)"),
                              ("EMN", TEAL, 1.5, "EMN ($55.85)"), ("XLB", AMBER, 1.4, "XLB (Materials ETF)")]:
        df = pd.read_csv(PX_DIR / f"{sym}.csv", parse_dates=["date"]).set_index("date").loc["2025-01-01":]
        idx = df["close"] / df["close"].iloc[0] * 100.0
        ax1.plot(df.index, idx, color=col, lw=lw, label=lbl)

    dow_df = pd.read_csv(PX_DIR / "DOW.csv", parse_dates=["date"]).set_index("date").loc["2025-01-01":]
    dow_idx = dow_df["close"] / dow_df["close"].iloc[0] * 100.0
    pk_dt = pd.Timestamp("2026-03-31")
    pk_y = float(dow_idx.asof(pk_dt))
    ax1.annotate("Mar 31, 2026 Peak:\n$42.74 (Hormuz Panic)", xy=(pk_dt, pk_y), xytext=(pd.Timestamp("2025-08-15"), 118),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2), fontsize=7.8, fontweight="bold", color=CRIMSON,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F5", ec=CRIMSON, lw=0.7))
    ax1.annotate("Dec 24: $26.06\n(-39.0% from peak)", xy=(dow_idx.index[-1], float(dow_idx.iloc[-1])),
                 xytext=(pd.Timestamp("2026-05-20"), 48), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.1),
                 fontsize=7.8, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#F1F5F9", ec=NAVY, lw=0.7))
    ax1.axvline(pd.Timestamp("2025-07-24"), color=SLATE, ls=":", lw=0.9)
    ax1.text(pd.Timestamp("2025-04-10"), 126, "Jul '25:\n-50% Div Cut", fontsize=7.2, color=SLATE, fontweight="bold")
    style_ax(ax1, "A. Relative Share Performance (Jan 2025 = 100)", "Price Index (Jan 2025 = 100)")
    ax1.set_ylim(40, 140)
    ax1.legend(loc="lower left", fontsize=7.5, frameon=True, facecolor="white")

    dec = m["ebitda_decomp"]
    cats = ["FY25\nTrough", "Sadara\nSusp.", "2026E\nSelf-Help", "Hormuz\nWindfall", "FY2026E\nHeadline", "Hormuz\nFade", "2027-28\nSelf-Help", "2028E\nMid-Cycle"]
    vals = [3256, 204, 700, 2090, 6250, -2090, 1040, 5200]
    bottoms = [0, 3256, 3460, 4160, 0, 4160, 4160, 0]
    cols = [SLATE, "#94A3B8", TEAL, CRIMSON, NAVY, "#FCA5A5", TEAL, BLUE]
    xi = np.arange(len(cats))
    for i in range(len(cats)):
        h = abs(vals[i])
        b = bottoms[i] if vals[i] >= 0 else bottoms[i]
        if i == 5:
            b = 4160
            h = 2090
        ax2.bar(xi[i], h, bottom=b, color=cols[i], width=0.62, edgecolor="white", lw=0.5)
        lbl = f"${vals[i]/1000:.2f}B" if i in (0, 4, 7) else (f"+${vals[i]/1000:.2f}B" if vals[i] > 0 else f"-${abs(vals[i])/1000:.2f}B")
        y_t = (b + h + 140) if vals[i] >= 0 else (b + h + 140)
        ax2.text(xi[i], y_t, lbl, ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#0F172A")
    ax2.set_xticks(xi)
    ax2.set_xticklabels(cats, fontsize=6.9, fontweight="bold")
    ax2.set_ylim(0, 7300)
    style_ax(ax2, "B. 2026E Windfall Decomposition ($M)", "Operating EBITDA ($M)")

    fig.suptitle("Exhibit 1: Solving the December 2026 De-Rating Puzzle — Market Refuses to Capitalize Hormuz Rent", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Yahoo Finance daily closes through Dec 24, 2026; SEC EDGAR FY2025 10-K & Q1–Q3 2026 10-Qs; companion global ethylene cost-curve model.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig1_market_puzzle_and_ebitda_bridge.png", dpi=300)
    plt.close(fig)

def make_fig2():
    df = pd.DataFrame(m["financial_model_11yr"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4))
    x = np.arange(len(df))
    bar_cols = [NAVY if t == "Audited" else BLUE for t in df["type"]]
    ax1.bar(x, df["op_ebitda_m"] / 1000.0, color=bar_cols, width=0.62, label="Operating EBITDA ($B)")
    ax1_r = ax1.twinx()
    ax1_r.plot(x, df["net_debt_ebitda_x"], color=CRIMSON, lw=2.0, marker="o", ms=4.5, label="Net Debt / EBITDA (x, RHS)")
    ax1_r.axhline(3.0, color=CRIMSON, ls="--", lw=0.9, alpha=0.7)
    ax1_r.text(0.2, 3.12, "BBB- Leverage Ceiling (~3.0x)", fontsize=7.2, color=CRIMSON, fontweight="bold")
    ax1_r.spines["top"].set_visible(False)
    ax1_r.set_ylabel("Net Financial Debt / EBITDA (x)", fontsize=8.5, fontweight="bold", color=CRIMSON)
    ax1_r.set_ylim(0, 5.2)
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["year"], fontsize=7.6, rotation=35, ha="right")
    ax1.set_ylim(0, 14.5)
    style_ax(ax1, "A. Operating EBITDA & Net Leverage Through the Cycle", "Operating EBITDA ($B)")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=7.3, frameon=True, facecolor="white")

    attr = df["attr_fcf_m"] / 1000.0
    div = df["common_div_m"] / 1000.0
    fcols = [TEAL if v >= 0 else CRIMSON for v in attr]
    ax2.bar(x - 0.16, attr, width=0.36, color=fcols, label="Attributable FCF (Post-NCI Dist., $B)")
    ax2.bar(x + 0.18, div, width=0.34, color=AMBER, alpha=0.88, label="Common Dividends Paid ($B)")
    ax2.axhline(0, color="#64748B", lw=0.8)
    ax2.annotate("2025 FCF -$1.63B\n-> 50% Div Cut", xy=(6, -1.63), xytext=(3.8, -1.9),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.0), fontsize=7.4, fontweight="bold", color=CRIMSON)
    ax2.set_xticks(x)
    ax2.set_xticklabels(df["year"], fontsize=7.6, rotation=35, ha="right")
    ax2.set_ylim(-2.3, 6.8)
    style_ax(ax2, "B. Attributable FCF (After Macquarie NCI) vs. Dividend", "$ Billions")
    ax2.legend(loc="upper right", fontsize=7.3, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 2: 11-Year Cycle Earnings, Net Leverage & Post-NCI Dividend Coverage (2019–2029E)", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: SEC EDGAR 10-K/10-Q audited filings (2019–2025); Estimates 2026E–2029E linked to companion ethylene Ex-Hormuz P&SP baseline & $340M–$380M/yr Macquarie NCI distributions.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig2_11yr_cycle_and_fcf.png", dpi=300)
    plt.close(fig)

def make_fig3():
    fig, ax = plt.subplots(figsize=(10.5, 4.3))
    methods = [
        "1. Diamond Carve-Out SOTP\n(Peer-Anchored 5.0x–8.5x)",
        "2. Core Ex-P2Z DCF + Overlays\n(Re-Levered Beta 1.20, 8.5% WACC)",
        "3. Normalized Mid-Cycle Comps\n(6.25x–7.25x on $5.20B EBITDA)",
        "4. Attributable Mid-Cycle FCF Yield\n(7.5%–8.5% Yield vs. 5.02% UST)",
        "5. Bull / Base / Bear Prob-Weighted\n(20% $38 | 55% Base | 25% $17)",
        "TRAP: Unadjusted DCF w/ Raw 2Y Beta\n(0.774 Hormuz Beta -> False Buy!)",
    ]
    lows = [m["sotp"]["per_share_low"], m["dcf_sensitivity_grid"][4]["mult_6.25"], m["comps_valuation"]["per_share_low"], 23.80, 17.00, m["dcf_naive_beta_sh"] - 2.0]
    mids = [m["sotp"]["per_share_base"], m["dcf_base"]["per_share"], m["comps_valuation"]["per_share_base"], m["comps_valuation"]["fcf_yield_check_sh"], m["prob_weighted_ev_sh"], m["dcf_naive_beta_sh"]]
    highs = [m["sotp"]["per_share_high"], m["dcf_sensitivity_grid"][0]["mult_6.25"], m["comps_valuation"]["per_share_high"], 29.80, 38.00, m["dcf_naive_beta_sh"] + 2.0]

    y = np.arange(len(methods))[::-1]
    for i in range(len(methods)):
        col = "#FCA5A5" if i == 5 else "#BFDBFE"
        ec = CRIMSON if i == 5 else NAVY
        ax.barh(y[i], highs[i] - lows[i], left=lows[i], height=0.46, color=col, edgecolor=ec, lw=1.2)
        ax.scatter([mids[i]], [y[i]], color=ec, s=55, zorder=5)
        ax.text(lows[i] - 0.5, y[i], f"${lows[i]:.2f}", ha="right", va="center", fontsize=7.6, color=SLATE, fontweight="bold")
        ax.text(highs[i] + 0.5, y[i], f"${highs[i]:.2f}", ha="left", va="center", fontsize=7.6, color=SLATE, fontweight="bold")
        ax.text(mids[i], y[i] + 0.28, f"${mids[i]:.2f}", ha="center", va="bottom", fontsize=7.8, color=ec, fontweight="bold")

    ax.axvline(m["price_current"], color=NAVY, lw=2.0, ls="--", label=f"Current Price (Dec 24): ${m['price_current']:.2f}")
    ax.axvline(m["price_target_12m"], color=TEAL, lw=2.0, ls="-", label=f"12M Price Target: ${m['price_target_12m']:.2f} ({m['upside_pct']:+.1f}%)")
    ax.set_yticks(y)
    ax.set_yticklabels(methods, fontsize=8.0, fontweight="bold")
    ax.set_xlim(11, 44)
    style_ax(ax, "Triangulated Equity Valuation per Share ($) — Including Naive Beta Distortion Warning", "")
    ax.set_xlabel("Implied Equity Value per Share ($ USD)", fontsize=8.8, fontweight="bold", color=SLATE)
    ax.legend(loc="lower right", fontsize=8.0, frameon=True, facecolor="white")
    fig.suptitle("Exhibit 3: Valuation Football Field — Fairly Priced on Economic Mid-Cycle Multiples", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Audited SEC Q3 2026 balance sheet ($13.38B Net Debt, $3.48B Economic NCI, 723.9M shares); includes +$0.44/sh R4 Hormuz Call & Path2Zero Go-Forward NPV.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig3_valuation_football_field.png", dpi=300)
    plt.close(fig)

def make_fig4():
    pdf = pd.DataFrame(m["peer_comps"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.5))

    offsets_p1 = {
        "DOW": (0.12, 0.25), "EMN": (0.12, -0.35), "LYB": (-0.05, 0.30),
        "WLK": (0.14, -0.22), "OLN": (0.12, -0.18), "CE": (-0.10, 0.26), "BASFY": (0.14, 0.05),
    }
    for _, r in pdf.iterrows():
        col = CRIMSON if r["ticker"] == "DOW" else (TEAL if r["ticker"] == "LYB" else BLUE)
        sz = max(70, r["mcap_m"] / 180.0)
        ax1.scatter(r["net_debt_ebitda_mid"], r["ev_ebitda_midcycle"], s=sz, color=col, alpha=0.82, edgecolors=NAVY, lw=1.0)
        dx, dy = offsets_p1.get(r["ticker"], (0.12, 0.15))
        ax1.text(r["net_debt_ebitda_mid"] + dx, r["ev_ebitda_midcycle"] + dy,
                 f"{r['ticker']} ({r['ev_ebitda_midcycle']:.1f}x)", fontsize=7.9, fontweight="bold", color=col)
    ax1.annotate("Pair Trade:\nLong LYB (4.8x, 1.5x ND)\nShort DOW (6.9x, 2.6x ND)",
                 xy=(1.51, 4.79), xytext=(2.8, 4.5), arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.3),
                 fontsize=7.8, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.3", fc="#F0FDF4", ec=TEAL, lw=0.8))
    style_ax(ax1, "A. Economic EV/Mid-Cycle EBITDA vs. Net Leverage", "Economic EV / Mid-Cycle EBITDA (x)")
    ax1.set_xlabel("Net Financial Debt / Mid-Cycle EBITDA (x)", fontsize=8.6, fontweight="bold", color=SLATE)
    ax1.set_xlim(1.0, 5.2)
    ax1.set_ylim(3.3, 9.0)

    et = m["ev_tiers"]
    tlbls = ["Headline EV /\n2026E Windfall\n(Value Trap)", "Economic EV /\nMid-Cycle\n($5.20B)", "S&P Credit-Adj EV /\nMid-Cycle\n(Leases+Pension)", "Economic EV /\nEx-Hormuz 2026\n($4.16B Run-Rate)"]
    tvals = [et["mult_headline_26e"], et["mult_econ_midcycle"], et["mult_sp_midcycle"], et["mult_econ_ex_hormuz_26"]]
    tcols = ["#94A3B8", BLUE, AMBER, CRIMSON]
    xi = np.arange(len(tlbls))
    bars = ax2.bar(xi, tvals, color=tcols, width=0.55)
    for b, v in zip(bars, tvals):
        ax2.text(b.get_x() + b.get_width()/2, v + 0.18, f"{v:.2f}x", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
    ax2.axhline(4.79, color=TEAL, ls="--", lw=1.2, label="LYB Mid-Cycle Benchmark (4.79x)")
    ax2.set_xticks(xi)
    ax2.set_xticklabels(tlbls, fontsize=7.4, fontweight="bold")
    ax2.set_ylim(0, 10.2)
    style_ax(ax2, "B. Deconstructing Dow's '5.4x Optical Bargain'", "Implied EV / EBITDA Multiple (x)")
    ax2.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 4: Audited Peer Valuation Map & Why DOW Is Not a Cheap 5.4x Stock", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: SEC EDGAR Q3 2026 Form 10-Qs & Dec 24, 2026 closes. Bubble area proportional to equity market cap. DOW Economic EV marks 49% Macquarie stake at $3.0B.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig4_peer_comps_and_ev_tiers.png", dpi=300)
    plt.close(fig)

def make_fig5():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4), gridspec_kw={"width_ratios": [1.0, 1.15]})

    mat = m["debt_maturities_m"]
    ks = list(mat.keys())
    vs = [mat[k] for k in ks]
    bars = ax1.bar(np.arange(len(ks)), vs, color=NAVY, width=0.58)
    for b, v in zip(bars, vs):
        ax1.text(b.get_x() + b.get_width()/2, v + 22, f"${v:.0f}M", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=NAVY)
    ax1.axhline(4142 / 4, color=TEAL, ls="--", lw=1.1, label="Avg Annual Liquidity Buffer (Q3 Cash $4.14B / 4)")
    ax1.set_xticks(np.arange(len(ks)))
    ax1.set_xticklabels(ks, fontsize=7.8, fontweight="bold")
    ax1.set_ylim(0, 1300)
    style_ax(ax1, "A. Audited 5-Year Debt Maturity Wall (Q3 2026 10-Q)", "Principal Maturing ($M)")
    ax1.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white")

    p2z = pd.DataFrame(m["path2zero"]["grid"])
    base_ov = p2z[p2z["capex_overrun_pct"] == 0]
    hi_ov = p2z[p2z["capex_overrun_pct"] == 15]
    cps = base_ov["carbon_premium_mt"].values
    ax2.plot(cps, base_ov["go_forward_irr_pct"], color=TEAL, lw=2.3, marker="o", ms=5.5, label="Go-Forward IRR (Base $6.5B Gross / $3.25B Rem. Net)")
    ax2.plot(cps, hi_ov["go_forward_irr_pct"], color=BLUE, lw=1.8, ls="--", marker="s", ms=5, label="Go-Forward IRR (+15% ATR CapEx Overrun)")
    ax2.plot(cps, base_ov["full_cycle_irr_pct"], color=CRIMSON, lw=2.2, marker="^", ms=5.5, label="Full-Cycle IRR (Incl. $1.95B Sunk Spend)")
    ax2.axhline(8.50, color=NAVY, lw=1.4, ls=":", label="DOW Corporate WACC Hurdle (8.50%)")
    ax2.fill_between(cps, 0, 8.50, color="#FEE2E2", alpha=0.35)
    ax2.text(8, 3.0, "Sub-WACC Value Destruction Zone", fontsize=7.6, fontweight="bold", color=CRIMSON)
    style_ax(ax2, "B. Path2Zero Sunk-Cost Dilemma: Full-Cycle vs. Go-Forward IRR", "After-Tax Project IRR (%)")
    ax2.set_xlabel("Realized Carbon Credit / Net-Zero PE Green Premium ($/MT)", fontsize=8.4, fontweight="bold", color=SLATE)
    ax2.set_xticks([0, 75, 150, 225])
    ax2.set_xticklabels(["$0/MT\n(No Prem.)", "$75/MT\n(TIER)", "$150/MT\n(CBAM/Scope3)", "$225/MT\n(Binding Cap)"], fontsize=7.6)
    ax2.set_ylim(2, 22)
    ax2.legend(loc="upper left", fontsize=7.0, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 5: Manageable Near-Term Maturity Wall vs. Path2Zero Capital-Allocation Sunk-Cost Trap", fontsize=11.3, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Dow Inc. Q3 2026 Form 10-Q XBRL debt maturity schedule ($4.14B cash + undrawn revolvers); Path2Zero modeled on $6.5B gross, $1.95B sunk, ~$1.3B Canadian ITCs.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig5_credit_maturity_and_path2zero.png", dpi=300)
    plt.close(fig)

if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    print("Generated charts in:", CHARTS)
