import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
m = json.loads((OUT / "model_summary.json").read_text())

def img_b64(fname: str) -> str:
    return "data:image/png;base64," + base64.b64encode((CHARTS / fname).read_bytes()).decode("ascii")

def build_html():
    et = m["ev_tiers"]
    ed = m["ebitda_decomp"]
    rw = m["rates_and_wacc"]
    sotp = m["sotp"]
    dcf = m["dcf_base"]
    p2z = m["path2zero"]
    ho = m["ethylene_model_inputs"]
    spot = ho["spot_feedstock_deck_dec22_2026"]

    comp_rows = ""
    for r in m["peer_comps"]:
        hl = ' style="background:#EFF6FF;font-weight:700;"' if r["ticker"] == "DOW" else (
             ' style="background:#F0FDF4;font-weight:600;"' if r["ticker"] == "LYB" else "")
        comp_rows += f"""
        <tr{hl}>
          <td><strong>{r['ticker']}</strong> &ndash; {r['name']}</td>
          <td class="num">${r['price']:.2f}</td>
          <td class="num">${r['mcap_m']/1000:.2f}B</td>
          <td class="num">${r['net_debt_m']/1000:.2f}B</td>
          <td class="num">${r['ev_econ_m']/1000:.2f}B</td>
          <td class="num">{r['ev_ebitda_2026e']:.2f}x</td>
          <td class="num"><strong>{r['ev_ebitda_midcycle']:.2f}x</strong></td>
          <td class="num">{r['net_debt_ebitda_mid']:.2f}x</td>
          <td class="num">{r['div_yield_pct']:.2f}%</td>
          <td class="num">{r['drawdown_from_peak_pct']:+.1f}%</td>
        </tr>"""

    sotp_rows = ""
    for seg in sotp["segments"]:
        sotp_rows += f"""
        <tr>
          <td>{seg['segment']}</td>
          <td class="num">${seg['ebitda_m']:,.0f}</td>
          <td class="num">{seg['mult_low']:.2f}x</td>
          <td class="num"><strong>{seg['mult_base']:.2f}x</strong></td>
          <td class="num">{seg['mult_high']:.2f}x</td>
          <td class="num">${seg['ev_low_m']:,.0f}</td>
          <td class="num"><strong>${seg['ev_base_m']:,.0f}</strong></td>
          <td class="num">${seg['ev_high_m']:,.0f}</td>
        </tr>"""

    fin_rows = ""
    for r in m["financial_model_11yr"]:
        if r["year"] in ("2019", "2020"):
            continue
        hl = ' style="background:#EFF6FF;font-weight:600;"' if r["year"] in ("2025", "2026E", "2028E") else ""
        fin_rows += f"""
        <tr{hl}>
          <td><strong>{r['year']}</strong></td>
          <td class="num">${r['revenue_m']/1000:.2f}</td>
          <td class="num"><strong>${r['op_ebitda_m']/1000:.2f}</strong></td>
          <td class="num">{r['ebitda_margin_pct']:.1f}%</td>
          <td class="num">${r['cfo_m']/1000:.2f}</td>
          <td class="num">${r['capex_m']/1000:.2f}</td>
          <td class="num">${r['nci_dist_m']/1000:.2f}</td>
          <td class="num"><strong>${r['attr_fcf_m']/1000:+.2f}</strong></td>
          <td class="num">${r['common_div_m']/1000:.2f}</td>
          <td class="num">{r['div_cov_x']:.2f}x</td>
          <td class="num">{r['net_debt_ebitda_x']:.2f}x</td>
        </tr>"""

    cred_rows = ""
    for c in m["credit_stress"]:
        cred_rows += f"""
        <tr>
          <td><strong>{c['scenario']}</strong></td>
          <td class="num">${c['ebitda_m']/1000:.2f}B</td>
          <td class="num">${c['cfo_m']/1000:.2f}B</td>
          <td class="num">${c['capex_m']/1000:.2f}B</td>
          <td class="num">-${c['nci_dist_m']/1000:.2f}B</td>
          <td class="num"><strong>${c['attr_fcf_m']/1000:+.2f}B</strong></td>
          <td class="num">{c['div_cov_x']:.2f}x</td>
          <td class="num">{c['ffo_adj_debt_pct']:.1f}%</td>
          <td>{c['credit_outcome']}</td>
        </tr>"""

    p2z_rows = ""
    for p in p2z["grid"]:
        if p["capex_overrun_pct"] == 25 and p["carbon_premium_mt"] in (75, 225):
            continue
        p2z_rows += f"""
        <tr>
          <td class="num">${p['carbon_premium_mt']:.0f}/MT</td>
          <td class="num">+{p['capex_overrun_pct']:.0f}% (${p['gross_capex_m']/1000:.1f}B)</td>
          <td class="num">${p['rem_net_capex_m']/1000:.2f}B</td>
          <td class="num">${p['steady_ebitda_m']:,.0f}M</td>
          <td class="num">{p['full_cycle_irr_pct']:.1f}%</td>
          <td class="num">${p['full_cycle_npv_m']:+,.0f}M</td>
          <td class="num"><strong>{p['go_forward_irr_pct']:.1f}%</strong></td>
          <td class="num"><strong>${p['go_forward_npv_m']:+,.0f}M</strong></td>
        </tr>"""

    dcf_grid_rows = ""
    for g in m["dcf_sensitivity_grid"]:
        hl = ' style="background:#EFF6FF;font-weight:700;"' if abs(g["wacc_pct"] - 8.50) < 0.01 else ""
        dcf_grid_rows += f"""
        <tr{hl}>
          <td><strong>{g['wacc_pct']:.2f}%</strong></td>
          <td class="num">${g['mult_5.50']:.2f}</td>
          <td class="num">${g['mult_6.00']:.2f}</td>
          <td class="num"><strong>${g['mult_6.25']:.2f}</strong></td>
          <td class="num">${g['mult_6.75']:.2f}</td>
          <td class="num">${g['mult_7.25']:.2f}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="author" content="Asher Grossman">
<title>Dow Inc. (NYSE: DOW) Equity &amp; Credit Research — December 2026</title>
<style>
  @page {{
    size: letter;
    margin: 0.56in 0.60in 0.62in 0.60in;
    @top-left {{ content: "GLOBAL CHEMICALS EQUITY & CREDIT RESEARCH | DOW INC. (NYSE: DOW)"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #64748B; letter-spacing: 0.5px; }}
    @top-right {{ content: "DECEMBER 24, 2026"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #64748B; }}
    @bottom-left {{ content: "Asher Grossman | Global Chemicals Equity & Credit Research"; font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #64748B; }}
    @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.4pt; color: #0F2942; font-weight: 600; }}
  }}
  @page :first {{
    margin-top: 0.40in;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}
  body {{
    font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    font-size: 9.0pt;
    line-height: 1.42;
    color: #0F172A;
    margin: 0;
  }}
  .banner {{
    background: #0F2942;
    color: white;
    padding: 15px 18px 13px 18px;
    border-bottom: 4px solid #1C7C7D;
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 14px;
  }}
  .banner-left {{ flex: 1; }}
  .banner-kicker {{
    font-size: 7.6pt;
    letter-spacing: 1.3px;
    text-transform: uppercase;
    color: #CBD5E1;
    margin-bottom: 3px;
    font-weight: 600;
  }}
  .banner h1 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 16.0pt;
    line-height: 1.15;
    margin: 0 0 5px 0;
    color: #FFFFFF;
  }}
  .banner-sub {{ font-size: 8.6pt; color: #E2E8F0; margin: 0; }}
  .rating-card {{
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.28);
    padding: 8px 12px;
    min-width: 175px;
    text-align: right;
  }}
  .rating-badge {{
    font-size: 9.5pt;
    font-weight: 800;
    color: #FDE68A;
    letter-spacing: 0.5px;
  }}
  .rating-pt {{
    font-size: 14.5pt;
    font-weight: 800;
    color: #FFFFFF;
    margin: 2px 0;
  }}
  .rating-meta {{ font-size: 7.4pt; color: #E2E8F0; line-height: 1.3; }}
  .meta-strip {{
    display: flex;
    justify-content: space-between;
    font-size: 7.9pt;
    color: #475569;
    border-bottom: 1px solid #CBD5E1;
    padding-bottom: 5px;
    margin-bottom: 9px;
  }}
  .bluf-box {{
    background: #F8FAFC;
    border-left: 4px solid #0F2942;
    border: 1px solid #E2E8F0;
    border-left-width: 4px;
    border-left-color: #0F2942;
    padding: 9px 13px;
    margin-bottom: 10px;
    break-inside: avoid;
  }}
  .bluf-title {{
    font-size: 8.2pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #0F2942;
    margin: 0 0 5px 0;
  }}
  .bluf-box ul {{ margin: 0; padding-left: 16px; }}
  .bluf-box li {{ margin-bottom: 3.5px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 7px;
    margin-bottom: 11px;
    break-inside: avoid;
  }}
  .kpi-card {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1D5B96;
    padding: 6px 7px;
    text-align: center;
  }}
  .kpi-card.warn {{ border-top-color: #B83227; }}
  .kpi-card.teal {{ border-top-color: #1C7C7D; }}
  .kpi-label {{ font-size: 6.8pt; text-transform: uppercase; color: #64748B; font-weight: 700; }}
  .kpi-val {{ font-size: 11.8pt; font-weight: 700; color: #0F2942; margin: 2px 0; }}
  .kpi-sub {{ font-size: 6.9pt; color: #475569; }}
  h2 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 11.6pt;
    color: #0F2942;
    border-bottom: 1.5px solid #0F2942;
    padding-bottom: 3px;
    margin: 13px 0 6px 0;
    break-after: avoid;
  }}
  h3 {{ font-size: 9.5pt; color: #1D5B96; margin: 9px 0 4px 0; break-after: avoid; }}
  p {{ margin: 0 0 6.5px 0; text-align: justify; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.5pt;
    margin: 7px 0 10px 0;
    font-variant-numeric: tabular-nums;
    break-inside: avoid;
  }}
  th {{
    background: #0F2942;
    color: white;
    font-weight: 600;
    text-align: left;
    padding: 4.5px 5.5px;
    border: 1px solid #0F2942;
  }}
  td {{ padding: 4px 5.5px; border-bottom: 1px solid #E2E8F0; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  th.num, td.num {{ text-align: right; }}
  .fig-wrap {{ margin: 8px 0 10px 0; text-align: center; break-inside: avoid; }}
  .fig-wrap img {{ width: 100%; max-width: 100%; border: 1px solid #E2E8F0; }}
  .sec-box {{
    background: #F0FDF4;
    border-left: 4px solid #1C7C7D;
    padding: 8px 12px;
    margin: 8px 0;
    font-size: 8.4pt;
    break-inside: avoid;
  }}
  .trade-box {{
    background: #EFF6FF;
    border-left: 4px solid #1D5B96;
    padding: 8px 12px;
    margin: 8px 0;
    font-size: 8.4pt;
    break-inside: avoid;
  }}
  .scope-box {{
    background: #F1F5F9;
    border: 1px solid #94A3B8;
    padding: 8px 12px;
    margin: 8px 0;
    font-size: 8.0pt;
    break-inside: avoid;
  }}
  .page-break {{ page-break-before: always; }}
  .small-note {{ font-size: 7.2pt; color: #64748B; margin-top: -5px; margin-bottom: 7px; }}
</style>
</head>
<body>

<div class="banner">
  <div class="banner-left">
    <div class="banner-kicker">Global Chemicals &amp; Materials Equity &amp; Credit Research | Institutional Initiation</div>
    <h1>Dow Inc. (NYSE: DOW): Windfall Mirage, Hidden NCI Leakage &amp; Credit-Capped Equity Value</h1>
    <p class="banner-sub">Decomposing the 2026 Hormuz Earnings Rebound, Diamond Infrastructure Carve-Out SOTP &amp; BBB&minus; Balance-Sheet Audit</p>
  </div>
  <div class="rating-card">
    <div class="rating-badge">{m['rating']}</div>
    <div class="rating-pt">PT: ${m['price_target_12m']:.2f}</div>
    <div class="rating-meta">
      Current: ${m['price_current']:.2f} ({m['upside_pct']:+.1f}%)<br>
      Div Yield: {m['div_yield_pct']:.2f}% ($1.40/sh)<br>
      Total Return: {m['total_return_pct']:+.1f}%<br>
      <em>Pair: Long LYB / Short DOW</em>
    </div>
  </div>
</div>

<div class="meta-strip">
  <span><strong>Author:</strong> Asher Grossman</span>
  <span><strong>Data Cut-Off:</strong> Dec 24, 2026 (SEC Q3 2026 10-Q; FRED Dec 22)</span>
  <span><strong>Credit Ratings:</strong> S&amp;P BBB&minus; (Neg) | Moody's Baa3 | Fitch BBB</span>
</div>

<div class="bluf-box">
  <div class="bluf-title">Executive Bottom Line Up Front (BLUF)</div>
  <ul>
    <li><strong>Rating &amp; Price Target — NEUTRAL ($25.50 PT vs. $26.06 Close; +3.2% Total Return):</strong> Dow's optical <strong>{et['mult_headline_26e']:.2f}&times; Headline EV / 2026E EBITDA ($6.25B)</strong> is a classic cyclical value trap. Adjusting for transient Strait of Hormuz feedstock windfalls (<strong>$2.09B</strong> of 2026E EBITDA), marking Macquarie's 49% Diamond Infrastructure stake to its <strong>$3.00B economic claim</strong> (vs. $1.02B GAAP book NCI), and valuing Dow on peer-anchored 2028E normalized mid-cycle EBITDA (<strong>$5.20B</strong>) reveals Dow already trades at <strong>{et['mult_econ_midcycle']:.2f}&times; Economic EV/Mid-Cycle EBITDA</strong> (<strong>{et['mult_sp_midcycle']:.2f}&times; S&amp;P Credit-Adjusted</strong>) vs. cleaner peer LyondellBasell at <strong>4.79&times;</strong>.</li>
    <li><strong>The Q2&rarr;Q3 2026 Proof That Windfall Margins Are Fading:</strong> Even as Brent held $96–$105/bbl and Henry Hub fell to $2.87/MMBtu in Q3 2026, Dow P&amp;SP Operating EBIT fell <strong>-54% QoQ</strong> ($1,278M &rarr; $585M) under Chinese Coal-to-Olefins (CTO) price ceilings and contracting U.S. physical demand (Housing Starts down -16% to 1,191k; Chemical Utilization at 72.3%). Stock has de-rated -39.0% from its March 31, 2026 peak ($42.74) for rational fundamental reasons.</li>
    <li><strong>Senior Macquarie Cash Leakage Tightens the Dividend Buffer:</strong> Monetizing 49% of Gulf Coast infrastructure raised $3.0B of survival cash, but noncontrolling interest distributions surged 2.5&times; to <strong>${m['nci_dist_9m26_m']:.0f}M paid in 9M 2026</strong> (~$350M–$380M/yr run-rate senior to common equity). At normalized $2.15B CapEx, Dow requires <strong>~$4.5B consolidated EBITDA</strong> just to cover its post-cut $1.01B common dividend organically.</li>
    <li><strong>Relative-Value Expression &amp; Falsification Trigger:</strong> We recommend <strong>Long LYB / Short DOW</strong> (LYB trades at <strong>4.79&times;</strong> mid-cycle vs. DOW <strong>6.87&times;</strong>, carries roughly half the net debt [$7.01B vs. $13.38B], zero Macquarie NCI leakage, zero Path2Zero CapEx overhang, and <strong>+51 bps positive dividend carry</strong> [5.88% vs. 5.37%]). <em>Falsification:</em> Verified Chinese cracker closures &gt;4 MMT/yr lifting global utilization &ge;85% alongside a Karen Carter decision to mothball Path2Zero would unlock $34–$38/sh upside.</li>
  </ul>
</div>

<div class="kpi-grid">
  <div class="kpi-card">
    <div class="kpi-label">Market Cap / Econ EV</div>
    <div class="kpi-val">${et['market_cap_m']/1000:.2f}B / ${et['economic_ev_m']/1000:.2f}B</div>
    <div class="kpi-sub">723.9M sh | $13.38B Net Debt</div>
  </div>
  <div class="kpi-card warn">
    <div class="kpi-label">Headline vs Econ Mult.</div>
    <div class="kpi-val">{et['mult_headline_26e']:.2f}&times; &rarr; {et['mult_econ_midcycle']:.2f}&times;</div>
    <div class="kpi-sub">8.59&times; Ex-Hormuz 2026E</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">SOTP / Core DCF / Comps</div>
    <div class="kpi-val">${sotp['per_share_base']:.2f} / ${dcf['per_share']:.2f} / ${m['comps_valuation']['per_share_base']:.2f}</div>
    <div class="kpi-sub">Blended Exact: ${m['blended_exact']:.2f}</div>
  </div>
  <div class="kpi-card warn">
    <div class="kpi-label">Re-Levered WACC</div>
    <div class="kpi-val">{rw['wacc_base_used_pct']:.2f}%</div>
    <div class="kpi-sub">10Y UST {rw['rf_10y_pct']:.2f}% | &beta;=1.20</div>
  </div>
  <div class="kpi-card teal">
    <div class="kpi-label">Pair Carry (LYB/DOW)</div>
    <div class="kpi-val">+51 bps</div>
    <div class="kpi-sub">LYB 5.88% vs DOW 5.37%</div>
  </div>
</div>

<h2>1. Solving the December 2026 Market Puzzle: Why DOW Trades at $26</h2>
<p>Between February and March 2026, military escalation across the Strait of Hormuz drove Brent crude from $63.65/bbl (2025Q4 average) toward its April 7 peak of $138.21/bbl while U.S. Henry Hub natural gas stayed near $2.70–$3.00/MMBtu. Equity investors initially capitalized Dow's widening North American ethane feedstock spread as a new petrochemical supercycle, bidding DOW shares to <strong>$42.74 on March 31, 2026</strong>. When Q2 2026 earnings printed—showing consolidated Operating EBITDA surging to ~$2.32B and Packaging &amp; Specialty Plastics (P&amp;SP) Operating EBIT exploding +514% QoQ to <strong>$1,278M (20.0% margin)</strong>—the superficial bull case looked vindicated.</p>

<p>Yet by December 24, 2026, DOW shares had fallen <strong>-39.0% from their March peak to $26.06</strong>, even as Brent crude still traded at <strong>${spot['brent_bbl']:.2f}/bbl</strong> (Q4 average $105.43) and Henry Hub sat at <strong>${spot['hh_mmbtu']:.2f}/MMBtu</strong> (a 34.5&times; oil-to-gas ratio). Our audited financial and commodity decomposition resolves this paradox cleanly: <strong>the equity market is looking through $2.09B of transient geopolitical rent</strong>. In Q3 2026, despite Brent remaining at $96.30 and U.S. gas falling sequentially, P&amp;SP Operating EBIT fell <strong>-54% QoQ to $585M (10.1% margin)</strong> as Chinese inland Coal-to-Olefins (CTO, running 95–98% utilization at $884/MT PE cash cost) capped Asian polymer pricing and elevated interest rates (10Y UST <strong>{rw['rf_10y_pct']:.2f}%</strong>) depressed U.S. housing starts to 1,191k SAAR and U.S. chemical utilization to 72.3%.</p>

<p>Decomposing FY2026E Operating EBITDA ($6.25B) into durable versus transient earnings components exposes why equity multiples compressed: <strong>$3.46B</strong> represents the trough structural baseline (FY2025 Operating EBITDA of $3.26B plus ~$0.20B of non-cash relief after Dow suspended equity-loss recognition on its zero-carrying-value Sadara joint venture); <strong>$0.70B</strong> represents verified self-help under <em>Transform to Outperform</em> and European asset exits (B&ouml;hlen, Schkopau, Barry); and <strong>$2.09B (33.4%)</strong> represents transient Hormuz feedstock rent. Stripping out the Hormuz rent leaves an Ex-Hormuz 2026 run-rate of <strong>$4.16B</strong>, building gradually to <strong>$5.20B consolidated ($4.85B attributable ex-NCI)</strong> by 2028E as self-help matures toward 65–75% of management's $2.0B gross target.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig1_market_puzzle_and_ebitda_bridge.png')}" alt="Market Puzzle and EBITDA Bridge">
</div>

<h2>2. Segment Economics, Management Execution &amp; Commodity Bridge</h2>
<p>Dow's operational architecture spans three economically distinct segments whose post-2019 cash-flow profile reflects raw cyclical exposure rather than specialty compounding:</p>
<ul>
  <li><strong>Packaging &amp; Specialty Plastics (~52% of sales; 2028E ex-tolling EBITDA $2.80B):</strong> Anchored by first-quartile U.S. Gulf Coast ethane crackers (Freeport, LA/TX complexes, ~80% first-quartile post-B&ouml;hlen closure) and differentiated INSITE metallocene catalysts (ELITE, INNATE, AFFINITY, plus the fully sold-out Poly 7 train commissioned Q2 2025). Customer re-qualification costs protect specialty spreads during moderate troughs, but commodity LLDPE/HDPE exports remain tethered to global operating rates (~80%) and Chinese capacity additions (+7.5 MMT net in 2027E Base). Per the companion <em>Global Ethylene Strategy</em> model, P&amp;SP EBITDA follows the 3-component bridge: <code>&Delta;EBITDA = $6.2M&middot;&Delta;M_USGC + $1.4M&middot;&Delta;M_EU + $145M&middot;&Delta;U_pp</code>—demonstrating why an oil cost-push shock (+$50/MT USGC, -$30/MT Europe drag = <strong>+$268M</strong>) delivers less than half the torque of a global demand recovery (<strong>+$598M</strong>).</li>
  <li><strong>Industrial Intermediates &amp; Infrastructure (~28% of sales; 2028E ex-tolling EBITDA $0.88B):</strong> Structural drag. Upstream MDI/TDI faces entrenched state-subsidized scale from Wanhua Chemical, driving a $(561)M Operating EBIT loss in FY2025 and prompting Dow to close 20% of North American propylene oxide capacity and place European polyurethanes under strategic review. While Q2–Q3 2026 EBIT rebounded to $246M and $176M, part of that swing reflected non-cash suspension of Sadara equity losses once book carrying value hit zero. We assign <strong>$0 equity value to Sadara</strong> while flagging off-balance-sheet parent credit guarantees as an asymmetric tail risk.</li>
  <li><strong>Performance Materials &amp; Coatings (~19% of sales; 2028E ex-tolling EBITDA $1.05B):</strong> Dow's sole structural growth asset. Silicones operate on a silicon-metal/methanol value chain decoupled from hydrocarbons; seven+ quarters of downstream silicone growth (EV thermal management, data-center cooling, personal care) buffered upstream Chinese siloxane oversupply and generated smooth Q1–Q3 2026 EBIT ($117M &rarr; $133M &rarr; $154M). Coatings remain constrained by 5.02% Treasury yields depressing residential construction (NAICS 321/337 payrolls down &gt;3%).</li>
  <li><strong>Management Credibility Under CEO Karen S. Carter (Appointed July 2026):</strong> Auditing FY2025–2026 disclosures establishes a clear execution profile: <em>credit controllable cost/cash execution, discount cyclical recovery forecasts</em>. Management delivered $400M of 2025 cost cuts on schedule, closed $3.0B in Macquarie Diamond proceeds, collected ~$1.0B+ in NOVA Chemicals litigation awards, and drove $1.13B of Q3 2026 free cash flow—yet missed Q2 2025 EBITDA guidance sharply ($703M vs. $944M Q1), cut the dividend 50% reactively in July 2025 without prior Q1 signaling, and escalated layoffs from 1,500 to 4,500 roles under January 2026's <em>Transform to Outperform</em>. Crucially, Dow is a net U.S. PE exporter—consistent with our companion <em>U.S. Tariffs</em> study, broad trade barriers do not shield Dow; domestic U.S. plastic-converter payrolls (NAICS 326) contracted -1.58% through November 2026.</li>
</ul>

<h2>3. Audited 11-Year Financial Trajectory &amp; Attributable Free Cash Flow Bridge</h2>
<p>Historical figures below are extracted directly from Dow Inc.'s audited SEC EDGAR Form 10-K/10-Q XBRL filings (2019–2025; 2021–2029E displayed). Forecasts incorporate finite cash severance and European remediation outflows (-$320M in 2027E, -$180M in 2028E pre-tax) and deduct rising Macquarie Diamond Infrastructure NCI cash distributions ($340M–$380M/yr) explicitly in arriving at <strong>Attributable FCF available to DOW common shareholders</strong>.</p>

<table>
  <thead>
    <tr>
      <th>Year ($B)</th>
      <th class="num">Net Sales</th>
      <th class="num">Op EBITDA</th>
      <th class="num">Margin</th>
      <th class="num">CFO</th>
      <th class="num">CapEx</th>
      <th class="num">NCI Dist.</th>
      <th class="num">Attr. FCF</th>
      <th class="num">Common Div</th>
      <th class="num">Div Cov.</th>
      <th class="num">Net Debt/EBITDA</th>
    </tr>
  </thead>
  <tbody>
    {fin_rows}
  </tbody>
</table>
<p class="small-note">Source: SEC EDGAR 10-K/10-Q filings (2021–2025 audited); 2026E reflects Q1–Q3 audited ($4.29B 9M CFO, $232M 9M NCI dist.) + Q4 guide; 2027E P&amp;SP linked to companion ethylene Ex-Hormuz baseline + $350M self-help.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig2_11yr_cycle_and_fcf.png')}" alt="11-Year Cycle Earnings and FCF">
</div>

<h2>4. Triangulated Valuation: Diamond Carve-Out SOTP, Core DCF &amp; Peer Comps</h2>
<p>Valuing Dow accurately requires avoiding two widespread institutional modeling traps: (1) <strong>Macquarie NCI Double-Counting</strong> (deducting Macquarie cash distributions inside DCF free cash flow while also deducting Macquarie's $3.0B stake from EV), and (2) <strong>Raw Beta Distortion</strong> (Dow's trailing 2-year raw equity beta vs. SPY is artificially depressed to <strong>{rw['beta_2y_raw']:.3f}</strong> by idiosyncratic 2025 dividend-cut selling and negative short-term correlation during the 2026 oil shock; using raw beta lowers WACC to {rw['wacc_naive_pct']:.2f}% and spuriously inflates DCF value by <strong>+${rw['naive_beta_dcf_inflation_sh']:.2f}/share to ${m['dcf_naive_beta_sh']:.2f}</strong>!). We eliminate both errors rigorously:</p>

<h3>Pillar 1 — Exact Diamond Infrastructure Carve-Out SOTP (40% Weight &rarr; ${sotp['per_share_base']:.2f}/sh)</h3>
<p>To prevent multiple-arbitrage bias, we carve out 100% of Diamond Infrastructure Solutions (~$720M annual EBITDA valued at Macquarie's actual 8.50&times; transaction multiple = <strong>$6,120M</strong>), charge the operating segments -$720M of arm's-length tolling fees so ex-tolling segment EBITDA sums strictly to <strong>$4,480M</strong> ($4,480M + $720M = $5,200M consolidated), anchor segment multiples strictly to live Dec 24, 2026 peer comps in a 5.02% Treasury world (LYB 4.79&times;, WLK 5.13&times;, OLN 4.06&times;, EMN 6.73&times;), add the ethylene model's 1-year R4 Hormuz Real-Option Call (<strong>+${sotp['r4_call_m']:.0f}M</strong>, 0&times; terminal multiple) and risk-adjusted Path2Zero Go-Forward NPV (<strong>+${sotp['p2z_overlay_m']:.0f}M</strong>), and deduct Q3 2026 Net Financial Debt ($13,381M) and Economic NCI ($3,480M = $3,000M Macquarie 49% + $480M legacy).</p>

<table>
  <thead>
    <tr>
      <th>SOTP Segment / Carve-Out (2028E Normalized Mid-Cycle)</th>
      <th class="num">EBITDA ($M)</th>
      <th class="num">Low</th>
      <th class="num">Base</th>
      <th class="num">High</th>
      <th class="num">EV Low ($M)</th>
      <th class="num">EV Base ($M)</th>
      <th class="num">EV High ($M)</th>
    </tr>
  </thead>
  <tbody>
    {sotp_rows}
    <tr style="background:#F1F5F9;font-weight:700;">
      <td>Operating Enterprise Value (Consolidated Identity = $5,200M)</td>
      <td class="num">$5,200</td>
      <td class="num">5.95x</td>
      <td class="num">6.60x</td>
      <td class="num">7.22x</td>
      <td class="num">${sotp['ev_low_m']:,.0f}</td>
      <td class="num">${sotp['ev_base_m']:,.0f}</td>
      <td class="num">${sotp['ev_high_m']:,.0f}</td>
    </tr>
    <tr>
      <td>(+) R4 Hormuz 1-Yr Real-Option Call ($319M) + Path2Zero Risk-Adj Go-Forward NPV (${sotp['p2z_overlay_m']:.0f}M)</td>
      <td class="num">&mdash;</td><td class="num">&mdash;</td><td class="num">&mdash;</td><td class="num">&mdash;</td>
      <td class="num">+${sotp['r4_call_m']+sotp['p2z_overlay_m']:,.0f}</td>
      <td class="num">+${sotp['r4_call_m']+sotp['p2z_overlay_m']:,.0f}</td>
      <td class="num">+${sotp['r4_call_m']+sotp['p2z_overlay_m']:,.0f}</td>
    </tr>
    <tr>
      <td>(&minus;) Audited Q3 2026 Net Financial Debt ($13,381M) &amp; Economic NCI ($3,480M)</td>
      <td class="num">&mdash;</td><td class="num">&mdash;</td><td class="num">&mdash;</td><td class="num">&mdash;</td>
      <td class="num">-$16,861</td><td class="num">-$16,861</td><td class="num">-$16,861</td>
    </tr>
    <tr style="background:#EFF6FF;font-weight:700;">
      <td>Implied Equity Value per Share (723.88M Shares)</td>
      <td class="num">&mdash;</td><td class="num">&mdash;</td><td class="num">&mdash;</td><td class="num">&mdash;</td>
      <td class="num">${sotp['per_share_low']:.2f}</td>
      <td class="num"><strong>${sotp['per_share_base']:.2f}</strong></td>
      <td class="num">${sotp['per_share_high']:.2f}</td>
    </tr>
  </tbody>
</table>

<h3>Pillar 2 — Core Ex-Path2Zero 5-Year DCF + Overlays (30% Weight &rarr; ${dcf['per_share']:.2f}/sh)</h3>
<p>To prevent terminal-year distortion from Path2Zero's 2027–2029 CapEx drain arriving before 2030+ EBITDA, we strip 100% of Path2Zero from Core UFCF (100% consolidated basis, <em>zero</em> NCI cash deduction inside UFCF, finite 2027–2028 cash severance included, and steady-state terminal sustaining CapEx converging toward D&amp;A at $2,580M vs. $2,880M D&amp;A). Using live December 2026 market rates—<strong>10Y UST {rw['rf_10y_pct']:.2f}%</strong>, 4.85% ERP, Hamada re-levered fundamental &beta; = <strong>{rw['beta_relevered_used']:.2f}</strong> (<em>K</em><sub>e</sub> = {rw['ke_relevered_pct']:.2f}%), BBB&minus; pre-tax debt cost {rw['kd_pretax_pct']:.2f}% (5.25% after-tax), and 9.5% Macquarie NCI cost—produces a computed WACC of {rw['wacc_computed_pct']:.2f}%, to which we add a +23 bps BBB&minus; Negative execution cushion for an <strong>8.50% Base WACC</strong>. Blending Gordon Growth (2.0%) and 6.25&times; Exit EBITDA yields a Core EV of ${dcf['core_ev_m']:,.0f}M; adding the Path2Zero and R4 overlays and deducting Net Debt ($13,381M) and Economic NCI ($3,480M) yields <strong>${dcf['per_share']:.2f}/share</strong>.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig3_valuation_football_field.png')}" alt="Valuation Football Field">
</div>

<h3>Pillar 3 — Audited Peer Comps &amp; Relative-Value Pair Trade (30% Weight &rarr; ${m['comps_valuation']['per_share_base']:.2f}/sh)</h3>
<p>Applying 6.75&times; Economic EV/EBITDA to $5.20B mid-cycle EBITDA (plus overlays, less Net Debt and Economic NCI) implies <strong>${m['comps_valuation']['per_share_base']:.2f}/share</strong>, corroborated by an 8.0% Attributable Mid-Cycle FCF Yield (~298 bps spread over 5.02% Treasuries) at <strong>${m['comps_valuation']['fcf_yield_check_sh']:.2f}/share</strong>. Blending 40% SOTP (${sotp['per_share_base']:.2f}) + 30% DCF (${dcf['per_share']:.2f}) + 30% Comps (${m['comps_valuation']['per_share_base']:.2f}) yields <strong>${m['blended_exact']:.2f} &rarr; $25.50 12-Month Price Target</strong> (Bull $38.00 [20%] / Base $25.50 [55%] / Bear $17.00 [25%] = <strong>${m['prob_weighted_ev_sh']:.2f}</strong> probability-weighted).</p>

<table>
  <thead>
    <tr>
      <th>Peer (Audited SEC Q3 2026 / Dec 24 Close)</th>
      <th class="num">Price</th>
      <th class="num">Mkt Cap</th>
      <th class="num">Net Debt</th>
      <th class="num">Econ EV</th>
      <th class="num">Econ EV/26E</th>
      <th class="num">Econ EV/Mid</th>
      <th class="num">ND/Mid</th>
      <th class="num">Div Yld</th>
      <th class="num">Off 26 Peak</th>
    </tr>
  </thead>
  <tbody>
    {comp_rows}
  </tbody>
</table>

<div class="fig-wrap">
  <img src="{img_b64('fig4_peer_comps_and_ev_tiers.png')}" alt="Peer Valuation and EV Tiering">
</div>

<div class="trade-box">
  <strong>Relative-Value Pair Trade — LONG LYB / SHORT DOW (Beta-Neutral):</strong> Both stocks fell ~40% off their March 31, 2026 Hormuz peaks, yet <strong>LYB trades at 4.79&times; mid-cycle EBITDA vs. DOW's 6.87&times;</strong> (a 2.08&times; discount) despite carrying nearly half Dow's net debt ($7.01B vs. $13.38B; 1.51&times; vs. 2.57&times; mid-cycle leverage), negligible NCI ($9M vs. $3.48B economic claim), zero Path2Zero CapEx drag, and verified <strong>+51 bps positive dividend carry</strong> (LYB 5.88% post-Q1 cut vs. DOW 5.37%). <em>Sizing &amp; Risk Controls:</em> Size beta-neutral (~1.25&times; LYB / 1.00&times; DOW given raw 2Y betas 0.59 vs. 0.77, or dollar-neutral for pure O&amp;P spread capture); primary downside risk is a deep R2 Bear O&amp;P trough where Dow's PM&amp;C silicones outperform LYB's purer olefin mix; enforce a -12% pair stop-loss or exit on Dow cancelling Path2Zero.
</div>

<div class="page-break"></div>

<h2>5. Credit, Liquidity, Second Dividend-Cut Stress Test &amp; Path2Zero Dilemma</h2>
<p>In February 2026, S&amp;P downgraded Dow to <strong>BBB&minus; (Negative Outlook)</strong> and Moody's cut to <strong>Baa3</strong>—leaving Dow one notch above Fallen Angel (High Yield) status. Positively, our Q3 2026 Form 10-Q XBRL audit confirms <strong>no acute near-term refinancing wall</strong>: Dow holds $4,142M in unrestricted cash against manageable annual principal maturities of $782M (2027), $765M (2028), $996M (2029), $1,046M (2030), and $878M (2031). The vulnerability is instead <strong>cash-flow coverage under S&amp;P Credit-Adjusted Debt</strong> ($17.52B gross debt + $1.37B operating leases + $3.76B tax-effected pension/OPEB + $1.50B 50% Macquarie preferred debt-equivalence = ~$20.0B adjusted net debt). In our Base 2027E case, standalone FFO/Adjusted Debt of <strong>17.0%</strong> defends BBB&minus; <em>only</em> because S&amp;P weights 2027E against 2026E's Hormuz cash flow (~26% FFO/Debt) on a two-year average. Because Macquarie's $350M–$380M annual Diamond distributions sit senior to common equity, a rapid Hormuz unwind (Downside/Bear below) drops standalone FFO/Adjusted Debt below 15%, forcing either a deep CapEx halt or a <strong>second 50% dividend cut</strong> (echoing leveraged peer Celanese's 95% cut to a 0.27% yield).</p>

<table>
  <thead>
    <tr>
      <th>2027E Credit &amp; Dividend Stress Regime</th>
      <th class="num">EBITDA</th>
      <th class="num">CFO</th>
      <th class="num">CapEx</th>
      <th class="num">NCI Dist.</th>
      <th class="num">Attr. FCF</th>
      <th class="num">Div Cov.</th>
      <th class="num">S&amp;P FFO/Debt</th>
      <th>Rating &amp; Capital-Allocation Outcome</th>
    </tr>
  </thead>
  <tbody>
    {cred_rows}
  </tbody>
</table>

<h3>Path2Zero ($6.5B Alberta Net-Zero Cracker, Late 2029): Full-Cycle Trap vs. Go-Forward Option</h3>
<p>Path2Zero crystallizes Karen Carter's hardest capital-allocation decision. Roughly 30% ($1.95B) is already sunk, while ~C$1.8B (~$1.30B USD) in Canadian APIP, CCUS, and Clean Hydrogen investment tax credits reduces remaining net cash outlay to <strong>~$3.25B</strong> over 2027–2029 (assuming on-budget execution). Our dual-lens model exposes the stark divergence between <strong>Full-Cycle IRR</strong> (sub-WACC 5.1%–8.6% without &ge;$125/MT green premiums—destroying shareholder value on original capital) and <strong>Go-Forward Incremental IRR</strong> (11.7%–14.2% at $75/MT Alberta TIER credits on remaining net cash, dropping below 10% if first-of-a-kind Linde autothermal reformer technology suffers a +15%–25% overrun). We recommend <strong>strictly phased milestone gating</strong> (preserving BBB&minus; liquidity) rather than either reckless full-speed spend or value-destroying abandonment of $1.3B in Canadian subsidies.</p>

<div class="fig-wrap">
  <img src="{img_b64('fig5_credit_maturity_and_path2zero.png')}" alt="Credit Maturity Wall and Path2Zero IRR">
</div>

<h2>6. Economic Security Framing &amp; Epistemic Scope</h2>
<div class="sec-box">
  <strong>Economic-Security &amp; Industrial-Base Assessment:</strong> Dow Inc. represents a live financial case study of <strong>Western industrial-base financialization under state-subsidized non-market overcapacity</strong>. Facing 40+ MMT of non-ROIC Chinese ethylene additions and Wanhua Chemical's subsidized MDI cost floor, America's largest pure-play chemical producer was forced by BBB&minus; credit thresholds to sell a 49% economic stake in core U.S. Gulf Coast pipeline, power, and environmental infrastructure (Diamond/Macquarie) and defer next-generation North American cracking capacity (Path2Zero) by two years just to defend investment-grade survival. The resulting structure leaves Western foundational materials cash flow increasingly dependent on episodic geopolitical shocks rather than durable mid-cycle capital returns.
</div>

<div class="scope-box">
  <strong>Analytical Scope &amp; Key Sensitivities:</strong><br>
  &bull; <em>High Confidence (Audited SEC / Live Market Facts):</em> Exact Q3 2026 balance sheet ($4.14B cash, $17.52B debt, $1.37B operating leases, $232M 9M NCI payouts, 5-year debt maturity wall), Q2&rarr;Q3 2026 sequential margin fade, live Dec 24, 2026 peer valuation multiples, and mathematical proof of naive raw-beta DCF inflation (+${rw['naive_beta_dcf_inflation_sh']:.2f}/sh).<br>
  &bull; <em>Key Uncertainties &amp; Sensitivities:</em> (1) S&amp;P's exact proprietary debt-equivalence weighting on Macquarie's Diamond distributions; (2) Realized 2027–2028 cost capture under <em>Transform to Outperform</em> (modeled at 65–75% of $2.0B gross target); (3) Commercial green-ethylene pricing premiums for Path2Zero beyond 2029 and Linde ATR scale-up CapEx variance.
</div>

<h2>Technical Appendix: DCF Sensitivity Grid &amp; Path2Zero Project Matrix</h2>
<div style="display:grid;grid-template-columns:1fr 1.25fr;gap:14px;align-items:start;">
  <div>
    <h3>Table A1: Core Ex-P2Z DCF + Overlays ($/sh)</h3>
    <table>
      <thead>
        <tr>
          <th>WACC / Exit Mult</th>
          <th class="num">5.50x</th>
          <th class="num">6.00x</th>
          <th class="num">6.25x</th>
          <th class="num">6.75x</th>
          <th class="num">7.25x</th>
        </tr>
      </thead>
      <tbody>{dcf_grid_rows}</tbody>
    </table>
    <p class="small-note">Base: 8.50% WACC, 2.0% terminal growth, 6.25x exit multiple -> ${dcf['per_share']:.2f}/sh (incl. +$0.44 R4 Call &amp; +${p2z['base_risk_adj_overlay_sh']:.2f} P2Z NPV). Naive 2Y raw beta (0.774 -> {rw['wacc_naive_pct']:.2f}% WACC) distorts DCF to ${m['dcf_naive_beta_sh']:.2f}/sh.</p>
  </div>
  <div>
    <h3>Table A2: Path2Zero Full-Cycle vs. Go-Forward Economics</h3>
    <table>
      <thead>
        <tr>
          <th class="num">Green Prem.</th>
          <th class="num">CapEx</th>
          <th class="num">Rem. Net</th>
          <th class="num">EBITDA</th>
          <th class="num">FC IRR</th>
          <th class="num">FC NPV</th>
          <th class="num">GF IRR</th>
          <th class="num">GF NPV</th>
        </tr>
      </thead>
      <tbody>{p2z_rows}</tbody>
    </table>
    <p class="small-note">FC = Full-Cycle (incl. $1.95B sunk); GF = Go-Forward incremental cash on remaining net CapEx after ~$1.30B Canadian APIP/CCUS/H2 ITCs; 8.50% WACC, 23% tax, 20-yr life.</p>
  </div>
</div>

<h3>Reproducibility &amp; Data Sources</h3>
<p>All historical financials, share counts, debt maturity profiles, peer comps, and market benchmarks are programmatically reproduced from archived official SEC EDGAR XBRL CompanyFacts JSONs (<code>DOW, LYB, WLK, EMN, OLN, CE</code>), Yahoo Finance daily CSVs through Dec 24, 2026, FRED rate feeds through Dec 23, 2026, and the companion ethylene model's <code>ethylene_dow_bridge.json</code> by running <code>src/dow_valuation_model.py</code> and <code>src/generate_charts.py</code>.</p>

</body>
</html>"""
    (OUT / "Dow_Inc_Institutional_Equity_Research_Dec2026.html").write_text(html, encoding="utf-8")
    print("Wrote HTML report:", OUT / "Dow_Inc_Institutional_Equity_Research_Dec2026.html")

if __name__ == "__main__":
    build_html()
