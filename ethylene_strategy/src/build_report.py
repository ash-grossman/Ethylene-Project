import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
summary = json.loads((OUT / "model_summary.json").read_text())

def img_b64(fname: str) -> str:
    b = (CHARTS / fname).read_bytes()
    return "data:image/png;base64," + base64.b64encode(b).decode("ascii")

def build_html() -> str:
    s = summary["spot_snapshot"]
    mc = summary["mc_student_t5"]
    mg = summary["mc_gaussian_comparison"]
    ho = mc["r4_real_option"]
    br = mc["bridge_equations"]
    oos_r = summary["oos_ppi_validation"]["ppi_resin"]
    oos_p = summary["oos_ppi_validation"]["ppi_petchem"]
    peers = summary["peers_2026_validation"]

    regime_rows = ""
    for r in mc["regime_summary"]:
        hl = ' style="background:#FEF2F2;font-weight:600;"' if r["id"] == "R4" else ""
        regime_rows += f"""
        <tr{hl}>
          <td><strong>{r['id']}</strong>: {r['name']}</td>
          <td class="num">{r['prob_pct']:.1f}%</td>
          <td class="num">${r['brent_mean']:.1f}</td>
          <td class="num">${r['hh_mean']:.2f}</td>
          <td class="num">{r['p_eth_cpg']:.1f}¢</td>
          <td class="num">{r['pmi_mean']:.1f}</td>
          <td class="num">{r['util_pct']:.1f}%</td>
          <td class="num">${r['m_usgc_pe']:.0f}</td>
          <td class="num">${r['m_nwe_pe']:.0f}</td>
          <td class="num"><strong>${r['dow_psp_ebitda_m']:,.0f}M</strong></td>
        </tr>"""

    oos_rows = ""
    for rr, rp in zip(oos_r["oos_series"], oos_p["oos_series"]):
        oos_rows += f"""
        <tr>
          <td>{rr['date'][:7]}</td>
          <td class="num">{rr['actual']:.2f}</td>
          <td class="num">{rr['predicted_oos']:.2f}</td>
          <td class="num">{rr['residual_pct']:+.2f}%</td>
          <td class="num">{rp['actual']:.2f}</td>
          <td class="num">{rp['predicted_oos']:.2f}</td>
          <td class="num">{rp['residual_pct']:+.2f}%</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="author" content="Asher Grossman">
<title>Global Ethylene Cost-Curve Mechanics &amp; Geopolitical Feedstock Risk — December 2026</title>
<style>
  @page {{
    size: letter;
    margin: 0.58in 0.62in 0.65in 0.62in;
    @top-left {{ content: "GLOBAL COMMODITIES & PETROCHEMICALS STRATEGY"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.5pt; color: #64748B; letter-spacing: 0.6px; }}
    @top-right {{ content: "DECEMBER 24, 2026"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.5pt; color: #64748B; }}
    @bottom-left {{ content: "Asher Grossman | Global Commodities & Petrochemicals Research"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.5pt; color: #64748B; }}
    @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.5pt; color: #0F2942; font-weight: 600; }}
  }}
  @page :first {{
    margin-top: 0.42in;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}
  body {{
    font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    font-size: 9.2pt;
    line-height: 1.44;
    color: #0F172A;
    margin: 0;
  }}
  .banner {{
    background: #0F2942;
    color: white;
    padding: 16px 20px 14px 20px;
    border-bottom: 4px solid #C97A16;
    margin-bottom: 12px;
  }}
  .banner-kicker {{
    font-size: 7.8pt;
    letter-spacing: 1.4px;
    text-transform: uppercase;
    color: #CBD5E1;
    margin-bottom: 4px;
    font-weight: 600;
  }}
  .banner h1 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 16.5pt;
    line-height: 1.18;
    margin: 0 0 6px 0;
    color: #FFFFFF;
    font-weight: 700;
  }}
  .banner-sub {{
    font-size: 9.0pt;
    color: #E2E8F0;
    margin: 0;
  }}
  .meta-strip {{
    display: flex;
    justify-content: space-between;
    font-size: 8.0pt;
    color: #475569;
    border-bottom: 1px solid #CBD5E1;
    padding-bottom: 6px;
    margin-bottom: 10px;
  }}
  .bluf-box {{
    background: #F8FAFC;
    border-left: 4px solid #0F2942;
    border-top: 1px solid #E2E8F0;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #E2E8F0;
    padding: 10px 14px;
    margin-bottom: 12px;
    break-inside: avoid;
  }}
  .bluf-title {{
    font-size: 8.5pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #0F2942;
    margin: 0 0 6px 0;
  }}
  .bluf-box ul {{
    margin: 0;
    padding-left: 16px;
  }}
  .bluf-box li {{
    margin-bottom: 4px;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 8px;
    margin-bottom: 12px;
    break-inside: avoid;
  }}
  .kpi-card {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1D5B96;
    padding: 7px 8px;
    text-align: center;
  }}
  .kpi-card.warn {{ border-top-color: #B83227; }}
  .kpi-card.teal {{ border-top-color: #1C7C7D; }}
  .kpi-label {{
    font-size: 7.0pt;
    text-transform: uppercase;
    color: #64748B;
    font-weight: 700;
    letter-spacing: 0.4px;
  }}
  .kpi-val {{
    font-size: 12.2pt;
    font-weight: 700;
    color: #0F2942;
    margin: 2px 0;
  }}
  .kpi-sub {{
    font-size: 7.0pt;
    color: #475569;
  }}
  h2 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 12.0pt;
    color: #0F2942;
    border-bottom: 1.5px solid #0F2942;
    padding-bottom: 3px;
    margin: 14px 0 7px 0;
    break-after: avoid;
  }}
  h3 {{
    font-size: 9.8pt;
    color: #1D5B96;
    margin: 10px 0 4px 0;
    break-after: avoid;
  }}
  p {{
    margin: 0 0 7px 0;
    text-align: justify;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.8pt;
    margin: 8px 0 11px 0;
    font-variant-numeric: tabular-nums;
    break-inside: avoid;
  }}
  th {{
    background: #0F2942;
    color: white;
    font-weight: 600;
    text-align: left;
    padding: 5px 6px;
    border: 1px solid #0F2942;
  }}
  td {{
    padding: 4.5px 6px;
    border-bottom: 1px solid #E2E8F0;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  th.num, td.num {{ text-align: right; }}
  .fig-wrap {{
    margin: 9px 0 11px 0;
    text-align: center;
    break-inside: avoid;
  }}
  .fig-wrap img {{
    width: 100%;
    max-width: 100%;
    border: 1px solid #E2E8F0;
  }}
  .callout {{
    background: #FFFBEB;
    border-left: 4px solid #C97A16;
    padding: 8px 12px;
    margin: 9px 0;
    font-size: 8.6pt;
    break-inside: avoid;
  }}
  .sec-box {{
    background: #F0FDF4;
    border-left: 4px solid #1C7C7D;
    padding: 8px 12px;
    margin: 9px 0;
    font-size: 8.6pt;
    break-inside: avoid;
  }}
  .scope-box {{
    background: #F1F5F9;
    border: 1px solid #94A3B8;
    padding: 8px 12px;
    margin: 10px 0;
    font-size: 8.2pt;
    break-inside: avoid;
  }}
  .eq {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    padding: 6px 10px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 8.0pt;
    margin: 6px 0 8px 0;
    color: #0F2942;
    break-inside: avoid;
  }}
  .page-break {{ page-break-before: always; }}
  .small-note {{ font-size: 7.4pt; color: #64748B; margin-top: -6px; margin-bottom: 8px; }}
</style>
</head>
<body>

<div class="banner">
  <div class="banner-kicker">Global Commodities &amp; Petrochemicals Risk Strategy | Geopolitical Supply-Shock Attribution</div>
  <h1>Global Ethylene Cost-Curve Mechanics, the 2026 Hormuz Shock &amp; Correlated Risk Attribution for Dow Inc.</h1>
  <p class="banner-sub">GPA 2145-16 Steam-Cracker Stoichiometry, Frozen Out-of-Sample 2026 Validation &amp; 10,000-Path Student-<em>t</em><sub>5</sub> Copula Monte Carlo</p>
</div>

<div class="meta-strip">
  <span><strong>Author:</strong> Asher Grossman</span>
  <span><strong>Market Cut-Off:</strong> December 24, 2026 (FRED/EIA Dec 22; SEC Q3 2026)</span>
  <span><strong>Companion Equity Report:</strong> Dow Inc. (NYSE: DOW)</span>
</div>

<div class="bluf-box">
  <div class="bluf-title">Executive Bottom Line Up Front (BLUF)</div>
  <ul>
    <li><strong>Core Verdict — Geopolitical Windfall Cannot Cure Structural Overcapacity:</strong> Despite Brent crude holding <strong>${s['brent_bbl']:.2f}/bbl</strong> against Henry Hub natural gas at <strong>${s['hh_mmbtu']:.2f}/MMBtu</strong> (a <strong>{s['brent_hh_ratio']:.1f}&times;</strong> oil-to-gas wedge giving U.S. Gulf Coast ethane crackers a <strong>${s['usgc_vs_asia_c2_adv_mt']:.0f}/MT</strong> cash-cost edge over Northeast Asian naphtha), global ethylene remains trapped near <strong>~80% utilization</strong> under 40+ MMT of post-2020 Chinese capacity additions.</li>
    <li><strong>The Q2&rarr;Q3 2026 Smoking Gun:</strong> Even with Brent pinned near $96–$105/bbl and U.S. gas falling in Q3 2026, Dow P&amp;SP Operating EBIT fell <strong>-54% QoQ</strong> ($1,278M &rarr; $585M), LyondellBasell dropped <strong>-31%</strong> ($1,543M &rarr; $1,067M), and Westlake sank <strong>-88%</strong> ($364M &rarr; $43M). Chinese inland Coal-to-Olefins (CTO, cash cost <strong>${s['china_cto_pe_mt']:.0f}/MT</strong> PE, running 95–98% utilization) and stagflationary demand destruction (U.S. Housing Starts down -16% to 1,191k; Chemical Capacity Utilization at 72.3%) rapidly capped margin pass-through.</li>
    <li><strong>Correlated 2027 Risk Distribution (10,000-Path Student-<em>t</em><sub>5</sub> Copula):</strong> Replacing broken independence assumptions with a mutually exclusive, collectively exhaustive (MECE) 4-regime Student-<em>t</em><sub>5</sub> copula yields an <strong>Ex-Hormuz 2027 Dow P&amp;SP EBITDA baseline of $2,360M</strong> (<strong>$2,710M</strong> including $350M Poly 7/<em>Transform</em> self-help) vs. <strong>$5,650M</strong> in a 15% Hormuz relapse tail (R4). We price R4 strictly as a <strong>1-year discounted after-tax FCF call option worth ${ho['v_call_1yr_ev_m']:.0f}M (+${ho['v_call_1yr_per_share']:.2f}/share)</strong> at <strong>0&times; terminal multiple</strong>.</li>
    <li><strong>Primary Non-Consensus Risk &amp; Falsification Trigger:</strong> Dec 22 Mont Belvieu propane surged <strong>+51% vs. Q3 to {s['propane_gal']*100:.1f}¢/gal</strong> as Middle East LPG curtailments pulled Asian buyers to U.S. export docks, raising risk that U.S. ethane breaks out of rejection (every +10¢/gal ethane surge cuts Dow EBITDA by ~$580M). <em>Falsification:</em> Sustained global operating rates &ge;85% driven by verified Chinese cracker retirements (&gt;4 MMT/yr) plus U.S. housing recovery &gt;1.45M SAAR would shift Dow into a durable cyclical upcycle.</li>
  </ul>
</div>

<div class="kpi-grid">
  <div class="kpi-card">
    <div class="kpi-label">Brent / HH Wedge</div>
    <div class="kpi-val">{s['brent_hh_ratio']:.1f}&times;</div>
    <div class="kpi-sub">${s['brent_bbl']:.2f}/bbl vs ${s['hh_mmbtu']:.2f}</div>
  </div>
  <div class="kpi-card teal">
    <div class="kpi-label">USGC vs Asia C2 Edge</div>
    <div class="kpi-val">${s['usgc_vs_asia_c2_adv_mt']:.0f}/MT</div>
    <div class="kpi-sub">${s['usgc_ethane_c2_mt']:.0f} vs ${s['asia_naphtha_c2_mt']:.0f}/MT</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">OOS 2026 Resin R&sup2;</div>
    <div class="kpi-val">{oos_r['oos_r2_vs_rw']:.2f}</div>
    <div class="kpi-sub">Corr {oos_r['oos_corr']:.2f} | RMSE {oos_r['oos_rmse_pct']:.1f}%</div>
  </div>
  <div class="kpi-card warn">
    <div class="kpi-label">2027 P&amp;SP 95% CVaR</div>
    <div class="kpi-val">${mc['dow_psp_ebitda_all_m']['cvar95']:,.0f}M</div>
    <div class="kpi-sub">t<sub>5</sub> vs ${mg['dow_psp_ebitda_all_m']['cvar95']:,.0f}M Gauss</div>
  </div>
  <div class="kpi-card teal">
    <div class="kpi-label">R4 Hormuz Call Value</div>
    <div class="kpi-val">+${ho['v_call_1yr_per_share']:.2f}/sh</div>
    <div class="kpi-sub">${ho['v_call_1yr_ev_m']:.0f}M EV (0&times; Term.)</div>
  </div>
</div>

<h2>1. The 2026 Strait of Hormuz Dislocation &amp; U.S. NGL Feedback Loop</h2>
<p>The March 2026 Strait of Hormuz maritime bottleneck delivered the sharpest regional petrochemical cost-curve shock since 2008. Daily FRED/EIA benchmark data show Brent crude surging from a 2025Q4 average of $63.65/bbl to an April 7, 2026 intraday settlement peak of <strong>${s['brent_2026_peak_bbl']:.2f}/bbl</strong> before retracing briefly after the mid-June U.S.-Iran Islamabad Memorandum of Understanding and stabilizing at <strong>${s['brent_bbl']:.2f}/bbl</strong> as of December 22, 2026 (Q4 average $105.43/bbl). Over the exact same window, abundant Permian associated gas and capped U.S. LNG feedgas capacity held Henry Hub natural gas at an average of $2.95/MMBtu in Q2, $2.87 in Q3, and <strong>${s['hh_mmbtu']:.2f}/MMBtu</strong> on December 22, opening a <strong>{s['brent_hh_ratio']:.1f}&times;</strong> oil-to-gas ratio—nearly triple the 12–15&times; post-2015 median.</p>

<p>Crucially, however, globalized U.S. Gulf Coast NGL export terminals prevented a clean, one-way windfall. Because roughly 35–40% of Asian seaborne LPG and naphtha transits Hormuz, Middle Eastern supply curtailments drove Asian propane dehydrogenation (PDH) and heating buyers directly to Texas export docks. FRED Mont Belvieu propane (<code>DPROPANEMBTX</code>) surged <strong>+51% sequentially</strong> from $0.75/gal in Q3 to <strong>${s['propane_gal']:.2f}/gal ({s['propane_gal']*100:.1f}¢/gal)</strong> on December 22—nearly doubling its 2025Q4 level ($0.63/gal). That surge raised USGC propane-fed ethylene cash costs to <strong>${s['usgc_propane_c2_mt']:.0f}/MT</strong> (over 3&times; ethane cracking), forcing flexible U.S. crackers onto maximum ethane slates, stripping propylene co-product credits, and pushing Mont Belvieu ethane upward via a convex fractionation/export recovery spread to an implied <strong>{s['implied_ethane_cpg_convex']:.1f}¢/gal</strong>.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig1_hormuz_feedstock_dislocation.png')}" alt="Hormuz Feedstock Dislocation">
</div>

<h2>2. GPA 2145-16 Mass-Balanced Global Ethylene Cost Curve</h2>
<p>To eliminate ungrounded spot-price interpolation, we anchor global cost-curve mechanics strictly in chemical-engineering mass balances (GPA 2145-16 physical constants) driven exclusively by audited daily FRED/EIA energy and FX benchmarks:</p>

<div class="eq">
USGC Ethane Cracker:  P_eth($/gal) = 0.0665 &times; P_HH + 0.060 + 0.14&middot;max(0, P_propane &minus; 0.90)  |  C_C2 = 1.27&middot;(742.3&middot;P_eth) &minus; R_coprod + $155/MT<br>
Naphtha Cracker:      P_naph($/MT) = 8.90 &times; (P_Brent + S_crack)  |  C_C2 = [3.15 &minus; (1.053&psi; + 0.991)]&middot;P_naph + C_conv (+ $52/MT EU ETS in NWE)<br>
Chinese Coal (CTO):   C_CTO_PE($/MT) = $875 &times; (P_Brent / $78)^0.165 in energy crises (0.30 coal pass-through &times; 55% coal/utility cost share)
</div>

<table>
  <thead>
    <tr>
      <th>Global Production Route</th>
      <th>Primary Feedstock &amp; Yield</th>
      <th class="num">Feed Cost (Dec 22)</th>
      <th class="num">Ethylene Cash ($/MT)</th>
      <th class="num">Integrated PE ($/MT)</th>
      <th>Strategic Structural Position (Dec 2026)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Middle East Ethane</strong></td>
      <td>Fixed-price gas (1.27 MT/MT)</td>
      <td class="num">~$1.75–$2.50/MMBtu</td>
      <td class="num">$215</td>
      <td class="num">$360</td>
      <td>Lowest cash cost globally, but Hormuz maritime insurance &amp; transit risk caps seaborne netbacks.</td>
    </tr>
    <tr>
      <td><strong>USGC Ethane (Dow Core)</strong></td>
      <td>Purity ethane (742.3 gal/MT; 1.27&times;)</td>
      <td class="num">{s['implied_ethane_cpg_convex']:.1f}¢/gal ($202/MT)</td>
      <td class="num"><strong>${s['usgc_ethane_c2_mt']:.0f}</strong></td>
      <td class="num"><strong>${s['usgc_ethane_pe_mt']:.0f}</strong></td>
      <td>First-quartile seaborne leader; insulated from oil shock; exposed to NGL export-pull tail.</td>
    </tr>
    <tr>
      <td><strong>China Inland CTO (Coal)</strong></td>
      <td>5.8 MT thermal coal / MT PE</td>
      <td class="num">~$95–$105/MT coal</td>
      <td class="num">~$740</td>
      <td class="num"><strong>${s['china_cto_pe_mt']:.0f}</strong></td>
      <td><strong>Decoupled from oil.</strong> Ran 95–98% during Hormuz shock, acting as Asia's structural price ceiling.</td>
    </tr>
    <tr>
      <td><strong>USGC Flexi-Cracker (Propane)</strong></td>
      <td>Mont Belvieu propane (2.38&times;)</td>
      <td class="num">{s['propane_gal']*100:.1f}¢/gal ($589/MT)</td>
      <td class="num">${s['usgc_propane_c2_mt']:.0f}</td>
      <td class="num">$1,190</td>
      <td>Uneconomic in Q4 2026 on LPG export pull; forced flexi-crackers onto 100% ethane.</td>
    </tr>
    <tr>
      <td><strong>NE Asia Naphtha</strong></td>
      <td>Open-spec naphtha (3.15&times; gross; 1.11&times; net)</td>
      <td class="num">~$784/MT (Dec 22)</td>
      <td class="num">${s['asia_naphtha_c2_mt']:.0f}</td>
      <td class="num">${s['asia_naphtha_pe_mt']:.0f}</td>
      <td>Marginal global price-setter in tight markets; deeply margin-negative below 82% utilization.</td>
    </tr>
    <tr>
      <td><strong>NW Europe Naphtha (+ETS)</strong></td>
      <td>Naphtha + 0.65 MT net CO<sub>2</sub> @ €75</td>
      <td class="num">~$770/MT + ${s['nwe_ets_carbon_drag_mt']:.0f} ETS</td>
      <td class="num"><strong>${s['nwe_naphtha_c2_mt']:.0f}</strong></td>
      <td class="num"><strong>${1.02*s['nwe_naphtha_c2_mt']+165:.0f}</strong></td>
      <td><strong>Structurally stranded.</strong> CBAM excludes petrochemicals; -$242/MT cash bleed in Q3 2026.</td>
    </tr>
  </tbody>
</table>

<p>The mass balance reveals two critical economic facts absent from standard industry commentary. First, at normal naphtha pricing ($560/MT), our co-product-adjusted net multiplier (<code>3.15 &minus; 2.044 = 1.106</code>) implies an ethylene-over-naphtha breakeven spread of $244/MT, matching S&amp;P Global's $250/MT industry benchmark within 2%. Second, above ~$75/bbl Brent, <strong>Chinese inland CTO shifts below coastal naphtha crackers on the global merit order</strong>. During the 2026 Hormuz spike, CTO assets (~21% of Chinese capacity) ran flat-out near 95–98% utilization, preventing Asian polymer prices from clearing at Japanese/Korean naphtha cash costs ($1,490+/MT) and capping Dow's export netbacks. Meanwhile, European naphtha crackers absorbed both high oil and an unshielded <strong>${s['nwe_ets_carbon_drag_mt']:.0f}/MT EU ETS cash carbon surcharge</strong> (as the EU's Carbon Border Adjustment Mechanism entered its definitive phase on January 1, 2026 without covering petrochemicals), driving over 4.3 MMT of permanent European exits.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig2_global_cost_curve_merit_order.png')}" alt="Global Ethylene Cost Curve Merit Order">
</div>

<div class="page-break"></div>

<h2>3. Strict Out-of-Sample 2026 Validation &amp; The Q2&rarr;Q3 Natural Experiment</h2>
<p>To prevent in-sample overfitting to 2026 geopolitical noise, we estimate an Error-Correction Distributed-Lag (ECM-DL) pass-through model strictly on monthly pre-shock FRED/BLS data from <strong>January 2015 through December 2025</strong> (<em>N</em> = {oos_r['n_train']} months, Newey-West HAC standard errors), freeze all parameters on December 31, 2025, and generate dynamic out-of-sample (OOS) predictions across January–November 2026 using only realized 2026 energy, housing (<code>HOUST</code>), and utilization (<code>CAPUTLG325S</code>) inputs. We test both the downstream <strong>BLS Plastics Material &amp; Resin Manufacturing PPI (<code>PCU325211325211</code>)</strong> and the upstream <strong>BLS Petrochemical Manufacturing PPI (<code>PCU325110325110</code>)</strong> to guard against resin-mix bias.</p>

<p>The frozen 2015–2025 cost-curve model predicts 2026's unprecedented shock with high fidelity: <strong>OOS R&sup2; = {oos_r['oos_r2_vs_rw']:.2f}</strong> (correlation <strong>{oos_r['oos_corr']:.2f}</strong>, RMSE <strong>{oos_r['oos_rmse_pct']:.1f}%</strong>) for Resin PPI and <strong>OOS R&sup2; = {oos_p['oos_r2_vs_rw']:.2f}</strong> (correlation <strong>{oos_p['oos_corr']:.2f}</strong>) for Petrochemical PPI. Importantly, the error-correction diagnostics expose a sharp structural contrast between upstream molecules and downstream polymers: upstream Petrochemicals (325110) exhibit strong, statistically significant cointegration with global cash costs (<code>ect_l1 = {oos_p['ecm_params']['ect_l1']:.3f}</code>, <em>p</em> = {oos_p['ecm_pvals']['ect_l1']:.3f}), whereas downstream Resins (325211) behave as a sticky short-run distributed-lag pass-through process with zero error-correction pull (<code>ect_l1 = {oos_r['ecm_params']['ect_l1']:+.3f}</code>, <em>p</em> = {oos_r['ecm_pvals']['ect_l1']:.3f}). Correspondingly, actual Petrochemical PPI jumped +48% Q1&rarr;Q2 above baseline Brent parity due to the Hormuz naphtha scarcity crack flipping to +$10–$20/bbl, whereas downstream Resin PPI rose only +13.3% Q1&rarr;Q2 (+10.1% YoY by Q4) and retraced faster in Q3–Q4 than Brent alone predicted—quantifying the dampening weight of Chinese CTO supply and depressed U.S. housing demand (<code>HOUST</code> down -16% to 1,191k).</p>

<div class="fig-wrap">
  <img src="{img_b64('fig3_oos_validation_and_peers.png')}" alt="OOS PPI Validation and Peer Natural Experiment">
</div>

<p>Audited Q1–Q3 2026 Form 10-Q filings provide an irrefutable firm-level natural experiment (Exhibit 3B). Ethane-advantaged olefin producers exploded in Q2 2026—<strong>Dow P&amp;SP EBIT +514% QoQ</strong> ($208M &rarr; $1,278M), <strong>LyondellBasell Operating Income +546%</strong> ($239M &rarr; $1,543M), and <strong>Westlake +$536M</strong> (-$172M &rarr; +$364M)—while true low-ethylene controls <strong>Eastman Chemical</strong> ($136M &rarr; $256M &rarr; $249M) and <strong>Dow's own PM&amp;C segment</strong> ($117M &rarr; $133M &rarr; $154M) moved smoothly. <em>(Methodological note: Chlor-alkali peer Olin was reclassified from control to derivative contrast after SEC/price audits revealed Olin buys cost-based Freeport ethylene from Dow for EDC production and peaked on March 31, 2026—the exact same day as DOW and LYB.)</em> Crucially, in Q3 2026—despite Brent still averaging $96.30/bbl and Henry Hub dropping to $2.87/MMBtu—<strong>Dow P&amp;SP EBIT collapsed -54% QoQ to $585M</strong>, LYB fell -31%, and WLK fell -88%, proving Q2's peak windfall was a transient restocking and scarcity spike rather than a permanent cost-curve reset.</p>

<h2>4. Structural Causal Identification &amp; Regime Probability Design</h2>
<p>Translating geopolitical feedstock dislocations into corporate earnings risk requires two explicit modeling disciplines that standard scenario trees often violate:</p>
<ul>
  <li><strong>Separating Post-Treatment Mediators from Macro Confounders (Exhibit 4):</strong> Treating Brent crude or Asian naphtha prices as a pre-treatment confounder when evaluating a Strait of Hormuz shock introduces textbook overcontrol bias. Maritime hostilities <em>cause</em> the oil and naphtha spike (<code>T1 &rarr; M1 &rarr; Margin</code>); energy benchmarks operate as a <strong>post-treatment mediator</strong>. Exhibit 4 maps the full structural transmission graph, cleanly distinguishing exogenous macro confounders (5.02% Treasury yields, housing starts, global PMI) from post-treatment feedstock and Chinese CTO mediators.</li>
  <li><strong>MECE Partitioning &amp; Joint Tail Dependence:</strong> Naive multi-factor scenario trees that multiply independent event probabilities and renormalize a partial slice of the sample space systematically violate Kolmogorov monotonicity and miss endogenous macro feedback (most notably stagflationary oil-to-PMI drag). Specifying four mutually exclusive, collectively exhaustive (MECE) macro-geopolitical regimes (&sum;&pi;<sub>r</sub> = 1.000) paired with a regime-switching 5-factor Student-<em>t</em><sub>5</sub> copula ensures valid probability bounds while explicitly capturing joint left-tail risk.</li>
</ul>

<div class="fig-wrap">
  <img src="{img_b64('fig4_structural_causal_dag.png')}" alt="Structural Causal Architecture">
</div>

<div class="page-break"></div>

<h2>5. 2027 Correlated Student-<em>t</em><sub>5</sub> Copula Monte Carlo &amp; Dow EBITDA Bridge</h2>
<p>We replace independent scenario buckets with an axiomatically valid, mutually exclusive and collectively exhaustive (MECE) 4-regime stochastic engine (<strong>10,000 simulated paths</strong>, deterministic seed 42). Within each regime, a 5-factor <strong>Student-<em>t</em><sub>5</sub> copula</strong> (&nu; = 5, verified positive-definite with minimum eigenvalue &ge; {min(mc['min_eigenvalues'].values()):.2f} across all regimes, transforming via the exact univariate <em>t</em><sub>5</sub> CDF) couples Brent crude, Henry Hub gas, Global Manufacturing PMI, Net Global Ethylene Capacity Additions (&Delta;<em>K</em><sub>net</sub>), and Regional Basis/Outage shocks. Critically, the copula switches correlation regimes to capture <strong>endogenous stagflation</strong>: &rho;(Brent, PMI) flips from <strong>+0.25</strong> in normal demand-pull regimes (R1/R3) to <strong>&minus;0.45</strong> in a Hormuz supply shock (R4), while Mont Belvieu propane &gt;$0.90/gal triggers convex ethane frac-spread expansion and Chinese CTO absorbs 0.165 Brent thermal-coal pass-through. In Base Case R1, we credit <strong>zero unverified Chinese "anti-involution" cracker closures</strong> (+7.5 MMT net 2027 additions on <em>Q</em><sub>2026</sub> = 193 MMT, <em>K</em><sub>2026</sub> = 241 MMT), confining enforced Chinese rationalization strictly to R3 Bull (+2.2 MMT net).</p>

<table>
  <thead>
    <tr>
      <th>2027 MECE Regime (Sum = 100.0%)</th>
      <th class="num">Prior</th>
      <th class="num">Brent</th>
      <th class="num">HH Gas</th>
      <th class="num">Ethane</th>
      <th class="num">PMI</th>
      <th class="num">Util.</th>
      <th class="num">USGC PE Mgn</th>
      <th class="num">NWE Mgn</th>
      <th class="num">Dow P&amp;SP EBITDA*</th>
    </tr>
  </thead>
  <tbody>
    {regime_rows}
  </tbody>
</table>
<p class="small-note">*Pure commodity baseline P&amp;SP EBITDA ($M, pre-self-help) via 3-component bridge: &Delta;EBITDA = $6.2M&middot;&Delta;M_USGC + $1.4M&middot;&Delta;M_EU + $145M&middot;&Delta;U_pp. Adding Dow's +$350M 2027E Poly 7 / Transform self-help increment lifts Ex-Hormuz 2027E P&amp;SP EBITDA to $2,710M ($3,195M all-regime mean).</p>

<div class="fig-wrap">
  <img src="{img_b64('fig5_mc_distributions_and_copula.png')}" alt="10000-Path Student-t5 Monte Carlo">
</div>

<p><strong>Tail-Dependence Audit (Student-<em>t</em><sub>5</sub> vs. Gaussian Copula):</strong> Standard Gaussian copulas possess zero asymptotic tail dependence (&lambda;<sub>L</sub> = &lambda;<sub>U</sub> = 0), systematically mispricing joint macro-energy drawdowns. Running identical seeds under both copulas shows that while full-sample mean Dow P&amp;SP EBITDA is similar (<strong>${mc['dow_psp_ebitda_all_m']['mean']:,.0f}M</strong> <em>t</em><sub>5</sub> vs. ${mg['dow_psp_ebitda_all_m']['mean']:,.0f}M Gaussian), <strong>95% Conditional Value-at-Risk (CVaR)</strong> drops to <strong>${mc['dow_psp_ebitda_all_m']['cvar95']:,.0f}M</strong> under Student-<em>t</em><sub>5</sub> vs. ${mg['dow_psp_ebitda_all_m']['cvar95']:,.0f}M under Gaussian—a <strong>-${mg['dow_psp_ebitda_all_m']['cvar95']-mc['dow_psp_ebitda_all_m']['cvar95']:.1f}M</strong> left-tail understatement when low crude, sluggish PMI, and heavy Chinese additions coincide. Moreover, there is a <strong>{mc['prob_psp_below_2500m_pct']:.1f}% probability</strong> that pure-commodity P&amp;SP EBITDA falls below $2.50B in 2027, threatening Dow's BBB&minus; credit buffer if Hormuz normalizes rapidly.</p>

<h3>Valuation Bridge to Companion Dow Inc. Equity Report</h3>
<p>Equity markets proved in H2 2026 (de-rating DOW -39% from $42.74 to $26.06) that wartime chokepoint margins do not warrant perpetual capitalization. This model feeds two cleanly separated valuation inputs directly into the companion Dow Inc. equity valuation:</p>
<ol style="margin:0 0 8px 0;padding-left:18px;">
  <li><strong>Ex-Hormuz Structural P&amp;SP Baseline (Regimes R1–R3 Renormalized):</strong> Mean pure-commodity P&amp;SP EBITDA = <strong>${ho['e_psp_ebitda_ex_hormuz_m']:,.0f}M</strong> (<strong>$2,710M</strong> incl. +$350M 2027E Poly 7/<em>Transform</em> self-help, building toward the $3,250M 2028E mid-cycle target as utilization moves toward 83–84%).</li>
  <li><strong>R4 Hormuz 1-Year Real-Option Call Value (0&times; Terminal Multiple):</strong> Expected incremental R4 EBITDA above Ex-Hormuz is <strong>+${ho['delta_ebitda_r4_m']:,.0f}M</strong> ($5,650M &minus; $2,360M). Pricing strictly as a discrete 1-year discounted after-tax cash flow: <code>V_call = 0.15 &times; $3,290.7M &times; (1 &minus; 0.22) &times; 0.90 / 1.085</code> (22% tax, 10% working-capital absorption, 8.50% WACC) yields <strong>${ho['v_call_1yr_ev_m']:.1f}M EV (+${ho['v_call_1yr_per_share']:.2f}/share)</strong>.</li>
  <li><strong>Why Demand Recovery Beats Oil Shocks 2.2&times; (Exhibit 6B):</strong> Under the 3-component bridge, an oil cost-push shock (+$50/MT USGC, -$30/MT Europe naphtha drag, flat utilization) adds <strong>+${br['oil_shock_50mt_usgc_minus30_eu_m']:.0f}M</strong> of P&amp;SP EBITDA, whereas a genuine global demand recovery (+$50/MT USGC, +$50/MT Europe, +1.5 pp utilization) adds <strong>+${br['demand_recovery_50mt_both_150bps_u_m']:.0f}M</strong>—more than double the earnings torque.</li>
</ol>

<div class="fig-wrap">
  <img src="{img_b64('fig6_capacity_balance_and_tornado.png')}" alt="Global Capacity Balance and Sensitivity Tornado">
</div>

<h2>6. Economic Security Implications &amp; Epistemic Scope</h2>
<div class="sec-box">
  <strong>Economic-Statecraft &amp; Supply-Chain Vulnerability Assessment:</strong> The 2026 Hormuz shock exposes a critical <strong>chokepoint asymmetry and mirror-imaging risk</strong> for Western economic-security analysts. Conventional models assumed Middle East oil disruptions symmetrically degrade China's petrochemical complex. Empirical 2026 performance disproves that assumption: <strong>Europe's oil-linked naphtha fleet suffered irreversible structural attrition</strong> (-$242/MT Q3 cash bleed plus unshielded EU ETS carbon costs), whereas <strong>China's domestic coal-to-olefins (CTO) complex operated at 95–98% utilization as a sovereign oil-insulated buffer</strong>. Simultaneously, treating Beijing's April 1, 2026 VAT export-rebate cancellations and "anti-involution" directives as assured capacity retirement risks classic policy mirror-imaging while ~25–30 MMT of state-backed 2026–2028 crackers remain under construction. Finally, December 2026's +51% jump in Mont Belvieu propane demonstrates that America's shale advantage is no longer hermetically sealed: globalized USGC NGL export terminals transmit Persian Gulf chokepoint shocks directly back into U.S. domestic feedstocks.
</div>

<div class="scope-box">
  <strong>Analytical Scope &amp; Key Uncertainties:</strong><br>
  &bull; <em>High Confidence (Observed &amp; Verified):</em> GPA 2145-16 regional cost hierarchy; frozen 2015–2025 ECM-DL out-of-sample predictive power on 2026 BLS PPIs (R&sup2; = 0.77–0.86); Q2&rarr;Q3 2026 sequential earnings contraction across DOW/LYB/WLK despite $96–$105 Brent; Student-<em>t</em><sub>5</sub> tail-risk divergence vs. Gaussian.<br>
  &bull; <em>Key Uncertainties &amp; Limitations:</em> (1) Regime priors (&pi;<sub>1</sub>..&pi;<sub>4</sub>) reflect structured Dec 2026 geopolitical calibration rather than market-implied option probabilities (no liquid 12-month Asian ethylene options exist); (2) Mont Belvieu purity ethane is derived via Henry Hub BTU floor + convex propane-triggered frac spread rather than proprietary OPIS daily spot feeds; (3) Physical pace of Chinese provincial cracker retirements under "anti-involution" remains unobservable until 2027 NBS run-rate audits.
</div>

<h2>Technical Appendix: Out-of-Sample Monthly Validation &amp; Model Specification</h2>
<p>Every statistic, chart, and table in this report is reproduced deterministically (<code>seed = 42</code>) by running <code>src/ethylene_cost_curve_and_mc.py</code> and <code>src/generate_charts.py</code> strictly against official CSV/JSON files archived in <code>data/raw/</code> (FRED/EIA series through Dec 22, 2026; SEC EDGAR XBRL filings through Q3 2026).</p>

<table>
  <thead>
    <tr>
      <th>2026 Month (Strict OOS)</th>
      <th class="num">Actual Resin PPI (325211)</th>
      <th class="num">Frozen ECM OOS Pred.</th>
      <th class="num">Resin Residual</th>
      <th class="num">Actual Petchem PPI (325110)</th>
      <th class="num">Frozen ECM OOS Pred.</th>
      <th class="num">Petchem Residual</th>
    </tr>
  </thead>
  <tbody>
    {oos_rows}
  </tbody>
</table>
<p class="small-note">Note: ECM-DL estimated strictly on 2015-01 through 2025-12 (N={oos_r['n_train']} months, Newey-West HAC 4 lags). Long-run cointegrating R&sup2; = {oos_r['lr_r2']:.3f} (Resin), {oos_p['lr_r2']:.3f} (Petchem). Zero 2026 target realizations fed back into recursive dynamic OOS forecast.</p>

<table>
  <thead>
    <tr>
      <th>Model Component</th>
      <th>Calibration &amp; Specification Summary</th>
      <th>Primary Source / Anchor</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Feedstock Stoichiometry</strong></td>
      <td>GPA 2145-16 mass balances: 742.3 gal/MT ethane (1.27&times; yield); 521 gal/MT propane (2.38&times;); 8.90 bbl/MT naphtha (3.15&times; gross, 1.106&times; net); +$52/MT NWE EU ETS.</td>
      <td>FRED/EIA daily spot energy &amp; FX feeds (through Dec 22, 2026).</td>
    </tr>
    <tr>
      <td><strong>Out-of-Sample Pass-Through</strong></td>
      <td>2-step Engle-Granger ECM-DL frozen on Dec 31, 2025 (Newey-West HAC, 4 lags); dynamic recursive 2026 forecast on Resin (325211) &amp; Petchem (325110) PPIs.</td>
      <td>BLS monthly PPIs, Fed Chemical CAPUTL, U.S. Housing Starts.</td>
    </tr>
    <tr>
      <td><strong>Stochastic Dependence</strong></td>
      <td>4-regime MECE partition (&sum;&pi;<sub>r</sub> = 1.000); 10,000-path 5-factor Student-<em>t</em><sub>5</sub> copula (&nu; = 5; &rho;(Brent, PMI) flips +0.25 &rarr; &minus;0.45 in R4) vs. Gaussian benchmark.</td>
      <td>2026 Q = 193 MMT, K = 241 MMT global balance; seed = 42.</td>
    </tr>
    <tr>
      <td><strong>Dow P&amp;SP Earnings Bridge</strong></td>
      <td>3-component mapping ($6.2M/&Delta;M<sub>USGC</sub> + $1.4M/&Delta;M<sub>EU</sub> + $145M/&Delta;U<sub>pp</sub>); Ex-Hormuz $2,360M (+$350M self-help = $2,710M) &amp; R4 1-Yr Call +${ho['v_call_1yr_per_share']:.2f}/sh.</td>
      <td>SEC EDGAR Q1–Q3 2026 10-Qs (DOW, LYB, WLK, EMN).</td>
    </tr>
  </tbody>
</table>

</body>
</html>"""
    (OUT / "Global_Ethylene_Supply_Shock_Strategy_Dec2026.html").write_text(html, encoding="utf-8")
    print("Wrote HTML report:", OUT / "Global_Ethylene_Supply_Shock_Strategy_Dec2026.html")

if __name__ == "__main__":
    build_html()
