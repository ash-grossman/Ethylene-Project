import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

NAVY = "#0F2942"
BLUE = "#1D5B96"
TEAL = "#1C7C7D"
CRIMSON = "#B83227"
AMBER = "#C97A16"
SLATE = "#52606D"
LIGHT_BG = "#F8FAFC"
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

daily = pd.read_csv(PROC / "daily_feedstock_cost_curve.csv", parse_dates=["date"]).set_index("date")
monthly = pd.read_csv(PROC / "monthly_ethylene_panel.csv", parse_dates=["date"]).set_index("date")
sim = pd.read_csv(PROC / "mc_10000_paths_t5.csv")
summary = json.loads((OUT / "model_summary.json").read_text())

def style_ax(ax, title="", ylabel=""):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if title:
        ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=8)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9, fontweight="bold", color=SLATE)
    ax.tick_params(labelsize=8.5)

def make_fig1():
    sub = daily.loc["2025-01-01":].copy()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.2), sharex=True, gridspec_kw={"height_ratios": [1.35, 1.0]})

    ax1.plot(sub.index, sub["brent"], color=NAVY, lw=1.8, label="Brent Crude ($/bbl, LHS)")
    ax1.plot(sub.index, sub["wti"], color=BLUE, lw=1.1, ls="--", alpha=0.8, label="WTI Crude ($/bbl, LHS)")
    ax1_r = ax1.twinx()
    ax1_r.plot(sub.index, sub["brent_hh_ratio"], color=CRIMSON, lw=1.2, alpha=0.75, label="Brent / Henry Hub Ratio (x, RHS)")
    ax1_r.spines["top"].set_visible(False)
    ax1_r.set_ylabel("Oil-to-Gas Ratio (Brent/HH)", fontsize=8.5, fontweight="bold", color=CRIMSON)
    ax1_r.tick_params(axis="y", labelcolor=CRIMSON, labelsize=8.5)
    ax1_r.set_ylim(5, 52)

    pk_dt = pd.Timestamp(summary["spot_snapshot"]["brent_2026_peak_date"])
    pk_val = summary["spot_snapshot"]["brent_2026_peak_bbl"]
    ax1.annotate(f"Hormuz Peak\n${pk_val:.2f} ({pk_dt.strftime('%b %d')})",
                 xy=(pk_dt, pk_val), xytext=(pd.Timestamp("2026-05-15"), 130),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2),
                 fontsize=8, fontweight="bold", color=CRIMSON,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F5", ec=CRIMSON, lw=0.7))
    ax1.axvline(pd.Timestamp("2026-03-01"), color=CRIMSON, ls=":", lw=1.0, alpha=0.8)
    ax1.axvline(pd.Timestamp("2026-06-15"), color=TEAL, ls=":", lw=1.0, alpha=0.8)
    ax1.text(pd.Timestamp("2026-06-18"), 52, "Jun 2026\nIslamabad MoU", fontsize=7.5, color=TEAL, fontweight="bold")
    ax1.annotate(f"Dec 22: ${sub['brent'].iloc[-1]:.2f}\nRatio: {sub['brent_hh_ratio'].iloc[-1]:.1f}x",
                 xy=(sub.index[-1], sub["brent"].iloc[-1]), xytext=(pd.Timestamp("2026-07-08"), 131),
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.0),
                 fontsize=7.8, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#F1F5F9", ec=NAVY, lw=0.7))

    style_ax(ax1, "A. Global Crude Shock vs. U.S. Oil-to-Gas Feedstock Wedge (Daily, 2025–Dec 2026)", "Crude Spot ($/bbl)")
    ax1.set_ylim(45, 148)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8, frameon=True, facecolor="white", framealpha=0.92)

    ax2.plot(sub.index, sub["propane"] * 100.0, color=AMBER, lw=1.7, label="Mont Belvieu Propane Spot (c/gal, FRED)")
    ax2.plot(sub.index, sub["p_eth_gal"] * 100.0, color=TEAL, lw=1.6, label="Implied USGC Purity Ethane (c/gal, Convex Frac Model)")
    ax2.axhline(90.0, color=AMBER, ls="--", lw=0.9, alpha=0.7, label="Propane Scarcity Trigger (90 c/gal)")
    ax2.annotate(f"Dec 22 Propane:\n{sub['propane'].iloc[-1]*100:.1f} c/gal (+51% vs Q3)",
                 xy=(sub.index[-1], sub["propane"].iloc[-1]*100), xytext=(pd.Timestamp("2026-08-20"), 118),
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.1),
                 fontsize=8, fontweight="bold", color="#92400E",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFFBEB", ec=AMBER, lw=0.7))
    style_ax(ax2, "B. U.S. Gulf Coast NGL Feedstock Divergence: LPG Export Pull vs. Shale Ethane Insulation", "Cents / Gallon (c/gal)")
    ax2.set_ylim(10, 140)
    ax2.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 1: Strait of Hormuz Energy Dislocation & U.S. NGL Feedback Loop", fontsize=12, fontweight="bold", color=NAVY, y=0.99)
    fig.text(0.01, 0.005, "Source: FRED / EIA (DCOILBRENTEU, DCOILWTICO, DHHNGSP, DPROPANEMBTX) through Dec 22, 2026; GPA 2145-16 engineering conversion.", fontsize=7.5, color=SLATE)
    plt.tight_layout(rect=[0, 0.02, 1, 0.96])
    fig.savefig(CHARTS / "fig1_hormuz_feedstock_dislocation.png", dpi=300)
    plt.close(fig)

def make_fig2():
    snap = summary["spot_snapshot"]
    labels = [
        "USGC Ethane\n(Dow Core)",
        "Middle East\nEthane (Fixed)",
        "China Inland\nCTO (Coal)",
        "NE Asia Naphtha\n(Marginal Setter)",
        "NW Europe Naphtha\n(+EU ETS Carbon)",
    ]
    q4_25 = [465, 360, 865, 915, 1020]
    q2_26 = [455, 360, 910, 1490, 1585]
    dec_26 = [snap["usgc_ethane_pe_mt"], 360, snap["china_cto_pe_mt"], snap["asia_naphtha_pe_mt"], round(1.02 * snap["nwe_naphtha_c2_mt"] + 165, 1)]

    x = np.arange(len(labels))
    w = 0.26
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    b1 = ax.bar(x - w, q4_25, width=w, color="#94A3B8", label="Pre-Shock (2025Q4 Avg, Brent $63.7)")
    b2 = ax.bar(x, q2_26, width=w, color=CRIMSON, label="Hormuz Peak Stress (2026Q2, Brent $102.6 + Crack)")
    b3 = ax.bar(x + w, dec_26, width=w, color=NAVY, label=f"Current Spot (Dec 22, 2026, Brent ${snap['brent_bbl']})")

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 18, f"${h:.0f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")

    ax.axhline(920, color=TEAL, ls="--", lw=1.1, label="China CTO Structural Price Ceiling Zone (~$885–$945/MT)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8, fontweight="bold")
    ax.set_ylim(0, 1780)
    style_ax(ax, "Integrated Polyethylene (PE) Cash Production Cost Across Global Feedstock Routes ($/MT)", "Cash Cost ($/MT PE)")
    ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white", ncol=2)
    fig.suptitle("Exhibit 2: Global Ethylene-to-PE Cash Cost Curve — Ethane Insulation vs. CTO Ceiling & EU ETS Bleed", fontsize=11.5, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: GPA 2145-16 mass-balanced steam-cracker model on FRED/EIA feedstocks (1.27 MT ethane; 3.15 MT naphtha net of 2.044 co-product credit; +$52/MT NW Europe EU ETS).", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig2_global_cost_curve_merit_order.png", dpi=300)
    plt.close(fig)

def make_fig3():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), gridspec_kw={"width_ratios": [1.15, 1.0]})

    res_df = pd.DataFrame(summary["oos_ppi_validation"]["ppi_resin"]["oos_series"])
    pet_df = pd.DataFrame(summary["oos_ppi_validation"]["ppi_petchem"]["oos_series"])
    dts = pd.to_datetime(res_df["date"])
    base_res = float(monthly.loc["2025-12-01", "ppi_resin"])
    base_pet = float(monthly.loc["2025-12-01", "ppi_petchem"])

    ax1.plot(dts, res_df["actual"] / base_res * 100, color=NAVY, lw=2.2, marker="o", ms=4.5, label="Actual Resin PPI (PCU325211)")
    ax1.plot(dts, res_df["predicted_oos"] / base_res * 100, color=BLUE, lw=1.8, ls="--", marker="s", ms=4, label=f"Frozen 2015–25 ECM OOS (R²={summary['oos_ppi_validation']['ppi_resin']['oos_r2_vs_rw']:.2f})")
    ax1.plot(dts, pet_df["actual"] / base_pet * 100, color=CRIMSON, lw=1.8, marker="^", ms=4.5, label="Actual Petchem PPI (PCU325110)")
    ax1.plot(dts, pet_df["predicted_oos"] / base_pet * 100, color=AMBER, lw=1.5, ls=":", label=f"Frozen Petchem OOS (R²={summary['oos_ppi_validation']['ppi_petchem']['oos_r2_vs_rw']:.2f})")

    ax1.axhline(100, color="#94A3B8", lw=0.8)
    ax1.annotate("Q2 Hormuz\nCrack Surge", xy=(pd.Timestamp("2026-05-01"), (pet_df["actual"]/base_pet*100).max()),
                 xytext=(pd.Timestamp("2026-01-15"), 155), arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.0),
                 fontsize=7.8, fontweight="bold", color=CRIMSON)
    ax1.annotate("Q3–Q4 CTO & Glut\nDampening", xy=(pd.Timestamp("2026-09-01"), (res_df["actual"]/base_res*100).iloc[8]),
                 xytext=(pd.Timestamp("2026-06-15"), 94), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.0),
                 fontsize=7.8, fontweight="bold", color=NAVY)
    style_ax(ax1, "A. Strict 2026 Out-of-Sample PPI Validation (Dec 2025 = 100)", "Index (Dec 2025 = 100)")
    ax1.set_ylim(88, 175)
    ax1.legend(loc="upper left", fontsize=7.3, frameon=True, facecolor="white")
    plt.setp(ax1.get_xticklabels(), rotation=30, ha="right")

    p = summary["peers_2026_validation"]
    qs = ["2026Q1\n(Pre-Shock)", "2026Q2\n(Hormuz Peak)", "2026Q3\n(Post-MoU)"]
    xi = np.arange(3)
    ax2.plot(xi, [p["DOW_PSP_EBIT"][k] for k in ["2026Q1","2026Q2","2026Q3"]], color=NAVY, lw=2.5, marker="o", ms=6, label="DOW P&SP EBIT (Ethane Cracker)")
    ax2.plot(xi, [p["LYB_OpInc"][k] for k in ["2026Q1","2026Q2","2026Q3"]], color=BLUE, lw=2.2, marker="s", ms=5.5, label="LYB OpInc (Ethane Peer)")
    ax2.plot(xi, [p["WLK_OpInc"][k] for k in ["2026Q1","2026Q2","2026Q3"]], color=TEAL, lw=1.8, marker="D", ms=5, label="WLK OpInc (Ethane/PVC Peer)")
    ax2.plot(xi, [p["EMN_OpInc"][k] for k in ["2026Q1","2026Q2","2026Q3"]], color=AMBER, lw=1.8, ls="--", marker="^", ms=5, label="EMN OpInc (Clean Control)")
    ax2.plot(xi, [p["DOW_PMC_EBIT_Control"][k] for k in ["2026Q1","2026Q2","2026Q3"]], color="#64748B", lw=1.8, ls=":", marker="v", ms=5, label="DOW PM&C EBIT (Internal Control)")
    ax2.axhline(0, color="#94A3B8", lw=0.8)
    ax2.annotate("-54% QoQ\n(Brent still $96)", xy=(2, 585), xytext=(1.35, 860),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2),
                 fontsize=8, fontweight="bold", color=CRIMSON,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F5", ec=CRIMSON, lw=0.7))
    ax2.set_xticks(xi)
    ax2.set_xticklabels(qs, fontsize=8.5, fontweight="bold")
    style_ax(ax2, "B. 2026Q1–Q3 Audited Earnings Proof ($M)", "Quarterly Operating EBIT / Income ($M)")
    ax2.set_ylim(-260, 1750)
    ax2.legend(loc="upper left", fontsize=7.2, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 3: Out-of-Sample Model Validation & The Q2→Q3 2026 Real-Time Natural Experiment", fontsize=11.5, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Frozen 2015–2025 ECM-DL on FRED/BLS PPIs; SEC EDGAR Q1–Q3 2026 Form 10-Q filings (DOW, LYB, WLK, EMN). OLN excluded as control due to EDC ethylene linkage.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig3_oos_validation_and_peers.png", dpi=300)
    plt.close(fig)

def make_fig4():
    fig, ax = plt.subplots(figsize=(11.0, 5.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, tc="#0F172A"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.2", facecolor=fc, edgecolor=ec, linewidth=1.4)
        ax.add_patch(p)
        ax.text(x + w/2, y + h - 2.1, title, ha="center", va="top", fontsize=8.3, fontweight="bold", color=tc)
        ax.text(x + w/2, y + h - 4.7, body, ha="center", va="top", fontsize=7.1, color="#334155", linespacing=1.25)

    def arrow(x1, y1, x2, y2, col=NAVY, ls="-", rad=0.0, lbl="", lx=0, ly=0):
        a = FancyArrowPatch((x1, y1), (x2, y2), connectionstyle=f"arc3,rad={rad}",
                            arrowstyle="-|>,head_length=5,head_width=3", color=col, lw=1.35, ls=ls)
        ax.add_patch(a)
        if lbl:
            ax.text(lx, ly, lbl, fontsize=6.8, fontweight="bold", color=col, ha="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    for cx, txt in [(11, "EXOGENOUS SHOCKS"), (38, "POST-TREATMENT MEDIATORS\n(Do NOT Condition On)"), (67, "MARKET CLEARING"), (89, "DOW INC. P&L")]:
        ax.text(cx, 53.5, txt, ha="center", va="center", fontsize=8.2, fontweight="bold", color=NAVY)

    box(2, 36, 18.5, 11, "T1: Strait of Hormuz", "Maritime blockade &\nLPG/Naphtha chokepoint\n(15% R4 Tail Prior)", "#FEF2F2", CRIMSON, CRIMSON)
    box(2, 20.5, 18.5, 11, "T2: China Capacity & Policy", "+7.5 MMT Base net adds;\nApr '26 VAT rebate cut;\nCTO runs 95–98%", "#FFFBEB", AMBER, "#92400E")
    box(2, 5, 18.5, 11, "C1: Global Macro / Rates", "5.02% UST -> HOUST 1,191k;\nGlobal PMI & CapUtil 72.3%\n(True Confounder)", "#EFF6FF", BLUE, BLUE)

    box(28.5, 38, 19.5, 10.5, "M1: Brent & Asian Naphtha", "Post-treatment mediator\nBrent $61->$138->$93;\nCrack -$6 to +$12/bbl", "#F8FAFC", CRIMSON, NAVY)
    box(28.5, 23, 19.5, 10.5, "M2: USGC NGLs & Ethane", "Propane $1.13 (+51%) pulls\nflexi-crackers to max ethane;\nConvex frac-spread trigger", "#F8FAFC", TEAL, NAVY)
    box(28.5, 8, 19.5, 10.5, "M3: Global Utilization & CTO", "Q/K slack (~79.8% Base);\nCTO ($884–$945) caps Asia;\nEU ETS -$242/MT closures", "#F8FAFC", AMBER, NAVY)

    box(56.5, 31, 20.5, 13, "Regional PE Price Clearing", "Logistic CTO vs. Naphtha:\nUSGC Export Netback (40%)\n+ US Domestic Contract (60%)", "#F0FDF4", TEAL, "#115E59")
    box(56.5, 12, 20.5, 13, "USGC vs. EU Margin Wedge", "USGC Integrated PE Margin\n(+$6.2M / $1/MT) vs.\nEU Naphtha Drag (+$1.4M)", "#F1F5F9", NAVY, NAVY)

    box(82.5, 18, 16, 22, "DOW P&SP EBITDA", "3-Component Bridge:\n$6.2M*dM_USGC\n+ $1.4M*dM_EU\n+ $145M*dU_pp\n\nEx-Hormuz: $2.36B\n(+350M Self-Help)\nR4 Call: +$0.44/sh", "#0F2942", NAVY, "white")
    for t in ax.texts[-1:]:
        t.set_color("#E2E8F0")

    arrow(20.5, 42, 28.5, 43.2, CRIMSON, lbl="+Oil/Crack", lx=24.5, ly=45.2)
    arrow(20.5, 38.5, 28.5, 29.5, CRIMSON, lbl="+LPG Pull", lx=24.2, ly=35.5)
    arrow(20.5, 36.5, 20.5, 16.0, CRIMSON, ls="--", rad=0.35, lbl="Stagflation\n(rho=-0.45)", lx=24.3, ly=20.0)
    arrow(20.5, 26, 28.5, 14.5, AMBER, lbl="Glut / CTO", lx=24.5, ly=19.8)
    arrow(20.5, 10.5, 28.5, 11.5, BLUE, lbl="Demand", lx=24.5, ly=9.0)
    arrow(20.5, 13, 28.5, 40.0, BLUE, ls="--", rad=-0.12)

    arrow(48, 43, 56.5, 39, CRIMSON)
    arrow(48, 28, 56.5, 20.5, TEAL)
    arrow(48, 13.5, 56.5, 34, AMBER)
    arrow(48, 12.5, 56.5, 16, AMBER)

    arrow(66.7, 31, 66.7, 25, TEAL)
    arrow(77, 36, 82.5, 33, NAVY)
    arrow(77, 19, 82.5, 24, NAVY)

    ax.set_title("Exhibit 4: Structural Causal & Economic Transmission Architecture", fontsize=11.5, fontweight="bold", color=NAVY, loc="left", pad=6)
    fig.text(0.01, 0.015, "Note: Brent and Asian naphtha operate as post-treatment mediators (M1) of a Strait of Hormuz disruption (T1) rather than pre-treatment confounders.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.96])
    fig.savefig(CHARTS / "fig4_structural_causal_dag.png", dpi=300)
    plt.close(fig)

def make_fig5():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), gridspec_kw={"width_ratios": [1.2, 1.0]})

    colors = {"R1": BLUE, "R2": SLATE, "R3": TEAL, "R4": CRIMSON}
    labels = {
        "R1": "R1 Base (45%)",
        "R2": "R2 Bear Glut (25%)",
        "R3": "R3 Bull Rebal. (15%)",
        "R4": "R4 Hormuz Tail (15%)",
    }
    bins = np.linspace(0, 7600, 48)
    data_list = [sim.loc[sim["regime"] == r, "dow_psp_ebitda"].values for r in ["R2", "R1", "R3", "R4"]]
    col_list = [colors[r] for r in ["R2", "R1", "R3", "R4"]]
    lbl_list = [labels[r] for r in ["R2", "R1", "R3", "R4"]]
    ax1.hist(data_list, bins=bins, stacked=True, color=col_list, alpha=0.86, label=lbl_list, edgecolor="white", lw=0.3)

    st = summary["mc_student_t5"]["dow_psp_ebitda_all_m"]
    ex = summary["mc_student_t5"]["dow_psp_ebitda_ex_hormuz_m"]
    gs = summary["mc_gaussian_comparison"]["dow_psp_ebitda_all_m"]
    ax1.axvline(ex["mean"], color=NAVY, lw=2.0, ls="-", label=f"Ex-Hormuz Mean: ${ex['mean']:,.0f}M")
    ax1.axvline(st["mean"], color=AMBER, lw=1.8, ls="--", label=f"All-Regime Mean: ${st['mean']:,.0f}M")
    ax1.axvline(st["p05_var95"], color=CRIMSON, lw=1.5, ls=":", label=f"95% VaR: ${st['p05_var95']:,.0f}M (t5 CVaR ${st['cvar95']:,.0f}M)")
    ax1.text(0.98, 0.62, f"Tail-Dependence Audit:\nStudent-t5 CVaR: ${st['cvar95']:,.0f}M\nGaussian CVaR:   ${gs['cvar95']:,.0f}M\nDiff: -${gs['cvar95']-st['cvar95']:.1f}M tail drag",
             transform=ax1.transAxes, ha="right", va="top", fontsize=7.6,
             bbox=dict(boxstyle="round,pad=0.35", fc="#F8FAFC", ec="#CBD5E1"))
    style_ax(ax1, "A. 2027 Dow P&SP EBITDA Distribution (10,000 Paths, Pre-Self-Help)", "Simulated Paths")
    ax1.set_xlabel("2027 Annualized Dow P&SP EBITDA ($M, Pure Commodity Baseline)", fontsize=8.8, fontweight="bold", color=SLATE)
    ax1.legend(loc="upper right", fontsize=7.2, frameon=True, facecolor="white")

    samp = sim.sample(1800, random_state=42)
    for r in ["R2", "R1", "R3", "R4"]:
        sub = samp[samp["regime"] == r]
        ax2.scatter(sub["brent"], sub["pmi"], s=11, alpha=0.45, color=colors[r], label=labels[r], edgecolors="none")
    for r, col, txt, xy in [("R1", BLUE, "R1 Demand Pull\n(rho = +0.25)", (72, 54.0)),
                            ("R4", CRIMSON, "R4 Stagflation\n(rho = -0.45)", (130, 42.5))]:
        sub = sim[sim["regime"] == r]
        m_sl, b_int = np.polyfit(sub["brent"], sub["pmi"], 1)
        xs = np.linspace(np.percentile(sub["brent"], 5), np.percentile(sub["brent"], 95), 40)
        ax2.plot(xs, m_sl * xs + b_int, color=col, lw=2.2)
        ax2.text(xy[0], xy[1], txt, fontsize=7.8, fontweight="bold", color=col,
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col, alpha=0.9))
    ax2.axhline(50.0, color="#94A3B8", ls="--", lw=0.9)
    style_ax(ax2, "B. Student-t5 Copula: Endogenous Stagflation Switching", "Global Manufacturing PMI")
    ax2.set_xlabel("Simulated 2027 Brent Crude ($/bbl)", fontsize=8.8, fontweight="bold", color=SLATE)
    ax2.set_xlim(42, 175)
    ax2.set_ylim(40, 58)

    fig.suptitle("Exhibit 5: 10,000-Path MECE Student-t5 Copula Monte Carlo — Tail Risk & Macro Feedback", fontsize=11.5, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Correlated 5-factor Student-t5 copula (nu=5, seed=42). Adding +$350M 2027E Poly 7/Transform self-help lifts Ex-Hormuz P&SP EBITDA to $2,710M ($3,195M all-regime mean).", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig5_mc_distributions_and_copula.png", dpi=300)
    plt.close(fig)

def make_fig6():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"width_ratios": [1.05, 1.05]})

    yrs = np.array([2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029])
    cap_base = np.array([201, 209, 217, 225, 233, 238, 241.0, 248.5, 255.0, 260.0])
    cap_bull = np.array([201, 209, 217, 225, 233, 238, 241.0, 243.2, 246.0, 249.5])
    dem_base = np.array([166, 171, 175, 180, 185, 189, 193.0, 198.2, 204.1, 210.5])

    u_base = dem_base / cap_base * 100.0
    u_bull = dem_base / cap_bull * 100.0

    ax1.bar(yrs - 0.17, cap_base, width=0.34, color="#CBD5E1", label="Global Nameplate Capacity (Base, MMT)")
    ax1.bar(yrs + 0.17, dem_base, width=0.34, color=BLUE, label="Global Ethylene Demand (MMT)")
    ax1_r = ax1.twinx()
    ax1_r.plot(yrs, u_base, color=NAVY, lw=2.2, marker="o", ms=4.5, label="Operating Rate — Base (%, RHS)")
    ax1_r.plot(yrs[6:], u_bull[6:], color=TEAL, lw=2.0, ls="--", marker="s", ms=4.5, label="Operating Rate — Bull Closures (%, RHS)")
    ax1_r.axhline(85.0, color=CRIMSON, ls=":", lw=1.1)
    ax1_r.text(2020.2, 85.4, "Healthy Margin Inflection (85%)", fontsize=7.3, color=CRIMSON, fontweight="bold")
    ax1_r.spines["top"].set_visible(False)
    ax1_r.set_ylabel("Global Operating Rate (%)", fontsize=8.5, fontweight="bold", color=NAVY)
    ax1_r.set_ylim(74, 90)
    style_ax(ax1, "A. Global Ethylene Capacity vs. Demand & Utilization (2020–2029E)", "Million Metric Tons (MMT)")
    ax1.set_ylim(0, 315)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=6.9, frameon=True, facecolor="white")

    drivers = [
        "Global Demand Recovery\n(+$50 USGC, +$50 EU, +1.5pp U)",
        "Oil Cost-Push Shock ONLY\n(+$50 USGC, -$30 EU, 0pp U)",
        "Ethane Frac Scarcity Risk\n(+10 c/gal Mont Belvieu Ethane)",
        "Global Operating Rate\n(+/- 2.0 pp Utilization)",
        "China Anti-Involution Bite\n(3.5 MMT Closures -> +1.2pp U)",
        "NW Europe Margin Bleed\n(-$100/MT EU Naphtha)",
    ]
    upside = [598, 268, 0, 290, 174, 0]
    downside = [-598, -268, -580, -290, 0, -140]
    yi = np.arange(len(drivers))[::-1]

    ax2.barh(yi, upside, height=0.55, color=TEAL, label="Upside EBITDA Impact ($M/yr)")
    ax2.barh(yi, downside, height=0.55, color=CRIMSON, label="Downside EBITDA Impact ($M/yr)")
    ax2.axvline(0, color=NAVY, lw=1.0)
    for y_pos, u_v, d_v in zip(yi, upside, downside):
        if u_v > 0:
            ax2.text(u_v + 15, y_pos, f"+${u_v}M", va="center", ha="left", fontsize=7.6, fontweight="bold", color=TEAL)
        if d_v < 0:
            ax2.text(d_v - 15, y_pos, f"-${abs(d_v)}M", va="center", ha="right", fontsize=7.6, fontweight="bold", color=CRIMSON)
    ax2.set_yticks(yi)
    ax2.set_yticklabels(drivers, fontsize=7.7)
    ax2.set_xlim(-760, 760)
    style_ax(ax2, "B. Dow P&SP EBITDA Torque: Why Demand > Oil Shocks", "")
    ax2.set_xlabel("Annualized P&SP EBITDA Impact ($M/yr)", fontsize=8.5, fontweight="bold", color=SLATE)
    ax2.legend(loc="lower right", fontsize=7.3, frameon=True, facecolor="white")

    fig.suptitle("Exhibit 6: Structural Overcapacity Timeline & Asymmetric Dow P&SP Earnings Sensitivity", fontsize=11.5, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.01, 0.01, "Source: Capacity balance anchored to 2026 Q=193 MMT, K=241 MMT (WoodMac/ICIS/S&P Global benchmarks); sensitivity per 3-component P&SP EBITDA bridge.", fontsize=7.3, color=SLATE)
    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(CHARTS / "fig6_capacity_balance_and_tornado.png", dpi=300)
    plt.close(fig)

if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()
    print("Generated charts in:", CHARTS)
