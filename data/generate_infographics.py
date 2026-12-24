#!/usr/bin/env python3
"""
Generates 6 publication-grade Heritage Editorial SVG infographics and renders
high-resolution 2x Retina PNGs (2800px wide) for Newport Cornucopia.
"""

import json
import math
import subprocess
import html
from pathlib import Path
from PIL import Image

BASE_DIR = Path("/Users/robgale/.gemini/antigravity/scratch/newport-high-street-cornucopia")
STATS_PATH = BASE_DIR / "data" / "summary_stats.json"
OUT_DIR = BASE_DIR / "infographics"
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Newport Cornucopia Heritage Editorial Palette
PALETTE = {
    "paper": "#F5EFE1",
    "paper_dark": "#EAE0CA",
    "paper_card": "#FAF6EC",
    "ink": "#1D1914",
    "ink_muted": "#5A4E3F",
    "ink_faint": "#8B7D6B",
    "burgundy": "#7C1F16",
    "brass": "#9A7432",
    "rule": "#3A3126",
    "rule_light": "#CFC3AC",
    "grid": "#DDD2BC",
}

# Ordered bottom-to-top for stacked charts
SECTOR_STYLE = [
    ("Apparel, Drapery & Footwear",       "Apparel & Footwear",         "#7C1F16"),  # Deep Oxblood
    ("Home, Hardware & Craft Makers",     "Home, Hardware & Crafts",    "#A65A2A"),  # Warm Sienna
    ("Food, Grocery & Provisions",        "Food, Grocery & Provisions", "#C89632"),  # Antique Ochre/Brass
    ("Specialist Retail, Print & Luxury", "Specialist Retail & Print",  "#2E6B6E"),  # Victorian Teal
    ("Finance, Legal & Professional",     "Finance, Legal & Offices",   "#274059"),  # Slate Navy
    ("Civic, Postal, Media & Utilities",  "Civic, Post & Press",        "#6E5073"),  # Muted Plum
    ("Health, Optical & Personal Care",   "Health, Optical & Salons",   "#547D58"),  # Sage Forest
    ("Charity, Discount & Betting",       "Charity, Discount & Betting","#C86446"),  # Terracotta
    ("Cafes, Dining & Fast Food",         "Cafes, Dining & Fast Food",  "#DF8A3B"),  # Amber Coral
    ("Pubs, Inns, Hotels & Nightlife",    "Pubs, Inns, Bars & Venues",  "#1B5742"),  # Tavern Emerald
]
SECTOR_COLOR = {k: c for k, _, c in SECTOR_STYLE}
SECTOR_SHORT = {k: s for k, s, _ in SECTOR_STYLE}

STATE_COLORS = {
    "Vacant": "#D94E3B",
    "Rebuilding": "#D1B375",
    "Market/Residential": "#7A8B99",
    "Demolished": "#B8AE9C",
    "Unknown": "#E2D8C3",
    "Blank": "#EFE7D6",
}

FONT_SERIF = "'Playfair Display', 'Georgia', 'Baskerville', 'Times New Roman', serif"
FONT_BODY = "'Libre Baskerville', 'Georgia', 'Baskerville', serif"
FONT_SANS = "'Plus Jakarta Sans', 'Helvetica Neue', 'Arial', sans-serif"
FONT_MONO = "'JetBrains Mono', 'Menlo', 'Consolas', monospace"


import re

def esc(text):
    cleaned = re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", str(text))
    return html.escape(cleaned)


def svg_header(w, h, title):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
  <title>{esc(title)}</title>
  <defs>
    <pattern id="diagHatch" width="8" height="8" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <rect width="8" height="8" fill="#DED4BE"/>
      <line x1="0" y1="0" x2="0" y2="8" stroke="#ABA08C" stroke-width="2"/>
    </pattern>
    <pattern id="vacantHatch" width="6" height="6" patternTransform="rotate(-45 0 0)" patternUnits="userSpaceOnUse">
      <rect width="6" height="6" fill="#FBEAE5"/>
      <line x1="0" y1="0" x2="0" y2="6" stroke="#D94E3B" stroke-width="2"/>
    </pattern>
  </defs>
  <style>
    .kicker {{ font-family: {FONT_SANS}; font-size: 11px; font-weight: 700; letter-spacing: 2.2px; text-transform: uppercase; fill: {PALETTE['burgundy']}; }}
    .title {{ font-family: {FONT_SERIF}; font-size: 30px; font-weight: 800; fill: {PALETTE['ink']}; }}
    .subtitle {{ font-family: {FONT_BODY}; font-size: 14.5px; fill: {PALETTE['ink_muted']}; }}
    .sec-head {{ font-family: {FONT_SERIF}; font-size: 16.5px; font-weight: 700; fill: {PALETTE['ink']}; }}
    .axis-lbl {{ font-family: {FONT_MONO}; font-size: 11.5px; fill: {PALETTE['ink_muted']}; }}
    .axis-title {{ font-family: {FONT_SANS}; font-size: 11.5px; font-weight: 700; letter-spacing: 0.8px; text-transform: uppercase; fill: {PALETTE['ink_muted']}; }}
    .annot-title {{ font-family: {FONT_SANS}; font-size: 11.5px; font-weight: 700; fill: {PALETTE['ink']}; }}
    .annot-sub {{ font-family: {FONT_SANS}; font-size: 10.8px; fill: {PALETTE['ink_muted']}; }}
    .legend-lbl {{ font-family: {FONT_SANS}; font-size: 12px; font-weight: 600; fill: {PALETTE['ink']}; }}
    .footer {{ font-family: {FONT_SANS}; font-size: 11px; fill: {PALETTE['ink_muted']}; }}
  </style>
  <!-- Broadsheet Paper Background & Double Frame -->
  <rect x="0" y="0" width="{w}" height="{h}" fill="{PALETTE['paper']}"/>
  <rect x="14" y="14" width="{w-28}" height="{h-28}" fill="none" stroke="{PALETTE['rule']}" stroke-width="1.5"/>
  <rect x="19" y="19" width="{w-38}" height="{h-38}" fill="none" stroke="{PALETTE['rule_light']}" stroke-width="1"/>
"""


def masthead_block(w, plate_label, title, subtitle):
    return f"""
  <text x="46" y="48" class="kicker">NEWPORT CORNUCOPIA · {esc(plate_label)}</text>
  <text x="{w-46}" y="48" text-anchor="end" class="kicker" style="fill:{PALETTE['brass']};">HIGH STREET ARCHIVE (1740–2026)</text>
  <line x1="46" y1="57" x2="{w-46}" y2="57" stroke="{PALETTE['rule']}" stroke-width="1.2"/>
  <text x="46" y="88" class="title">{esc(title)}</text>
  <text x="46" y="111" class="subtitle">{esc(subtitle)}</text>
  <line x1="46" y1="124" x2="{w-46}" y2="124" stroke="{PALETTE['rule_light']}" stroke-width="1"/>
"""


def footer_block(w, h, note):
    return f"""
  <line x1="46" y1="{h-48}" x2="{w-46}" y2="{h-48}" stroke="{PALETTE['rule_light']}" stroke-width="1"/>
  <text x="46" y="{h-30}" class="footer">{esc(note)}</text>
  <text x="{w-46}" y="{h-30}" text-anchor="end" class="footer" style="font-weight:700; fill:{PALETTE['burgundy']};">NEWPORT CORNUCOPIA</text>
</svg>
"""


def rolling_avg(arr, radius=1):
    out = []
    n = len(arr)
    for i in range(n):
        lo = max(0, i - radius)
        hi = min(n, i + radius + 1)
        out.append(sum(arr[lo:hi]) / (hi - lo))
    return out


# ==============================================================================
# INFOGRAPHIC 1: THE CHANGING SOUL OF NEWPORT HIGH STREET (1744–2026)
# ==============================================================================
def build_infographic_1(data):
    w, h = 1400, 960
    svg = [svg_header(w, h, "The Changing Soul of Newport High Street (1744–2026)")]
    svg.append(masthead_block(
        w, "PLATE I · SECTOR COMPOSITION",
        "The Changing Soul of Newport High Street (1744–2026)",
        "Share of occupied ground-floor commercial frontages across ten trade sectors (1844–2026), preceded by the 1744–1843 coaching-inn prologue"
    ))

    # --- Prologue Strip (1744–1843) ---
    px0, px1, py0, ph = 70, 1210, 138, 66
    svg.append(f'<rect x="{px0}" y="{py0}" width="{px1-px0}" height="{ph}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{px0+14}" y="{py0+19}" class="annot-title" style="fill:{PALETTE["burgundy"]};">PROLOGUE (1744–1843): FROM COACHING THOROUGHFARE TO MARKET TOWN</text>')
    svg.append(f'<line x1="{px0+14}" y1="{py0+38}" x2="{px1-14}" y2="{py0+38}" stroke="{PALETTE["brass"]}" stroke-width="2"/>')

    prologue_events = [
        (1744, "1744: Heathcock Inn (No. 1)"),
        (1753, "1753: King's Head Inn (No. 7-8)"),
        (1785, "1785: Carpenters Arms (No. 9)"),
        (1821, "1821: Masonic Hall (No. 15)"),
        (1822, "1822: Pigot's Directory & John Frost"),
        (1839, "1839: Chartist Rising & Dock Boom"),
    ]
    # Position evenly with clean spacing to guarantee zero overlap
    positions = [px0 + 18, px0 + 198, px0 + 388, px0 + 572, px0 + 748, px0 + 950]
    for (eyr, elbl), ex in zip(prologue_events, positions):
        svg.append(f'<circle cx="{ex}" cy="{py0+38}" r="4.5" fill="{PALETTE["burgundy"]}" stroke="{PALETTE["paper_card"]}" stroke-width="1.5"/>')
        svg.append(f'<text x="{ex}" y="{py0+56}" class="annot-sub" style="font-weight:600; fill:{PALETTE["ink"]};">{esc(elbl)}</text>')

    # Callout box on right of Prologue
    svg.append(f'<rect x="1224" y="{py0}" width="130" height="{ph}" rx="4" fill="{PALETTE["burgundy"]}"/>')
    svg.append(f'<text x="1289" y="{py0+26}" text-anchor="middle" style="font-family:{FONT_SERIF}; font-size:20px; font-weight:800; fill:#FFF;">56.1%</text>')
    svg.append(f'<text x="1289" y="{py0+43}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:10px; font-weight:600; fill:#F5EFE1;">Hospitality &amp; Dining</text>')
    svg.append(f'<text x="1289" y="{py0+56}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:10px; fill:#E6D7C3;">share in 2026</text>')

    # --- Main 100% Stacked Area Chart (1844–2026) ---
    years = list(range(1844, 2027))
    cx0, cx1 = 70, 1172
    cy0, cy1 = 248, 728
    cw = cx1 - cx0
    ch = cy1 - cy0

    def x_of(yr):
        return cx0 + (yr - 1844) / (2026 - 1844) * cw

    def y_of(pct):
        return cy1 - (pct / 100.0) * ch

    # Smooth raw shares with 3-yr window (radius=1) so 1-year directory jitter doesn't create visual sawteeth, keeping exact endpoints
    sec_keys = [k for k, _, _ in SECTOR_STYLE]
    raw_shares = {k: [] for k in sec_keys}
    for yr in years:
        yd = data["yearly"][str(yr)]
        tot = max(1, yd["active_plots"])
        for k in sec_keys:
            raw_shares[k].append(100.0 * yd["sectors"][k] / tot)

    smooth_shares = {k: rolling_avg(raw_shares[k], radius=1) for k in sec_keys}
    # Re-normalize each year to exactly 100.0% and preserve exact 1844 and 2026 endpoints
    for idx in range(len(years)):
        if idx in (0, len(years) - 1):
            for k in sec_keys:
                smooth_shares[k][idx] = raw_shares[k][idx]
        else:
            s = sum(smooth_shares[k][idx] for k in sec_keys)
            for k in sec_keys:
                smooth_shares[k][idx] = 100.0 * smooth_shares[k][idx] / s

    # Build cumulative stacks
    cum_bottom = [0.0] * len(years)
    band_mid_1910 = {}
    band_end_2026 = {}

    for k, short_lbl, color in SECTOR_STYLE:
        vals = smooth_shares[k]
        cum_top = [b + v for b, v in zip(cum_bottom, vals)]

        # Construct SVG polygon points
        top_pts = [f"{x_of(yr):.1f},{y_of(t):.1f}" for yr, t in zip(years, cum_top)]
        bot_pts = [f"{x_of(yr):.1f},{y_of(b):.1f}" for yr, b in reversed(list(zip(years, cum_bottom)))]
        pts_str = " ".join(top_pts + bot_pts)
        svg.append(f'<polygon points="{pts_str}" fill="{color}" fill-opacity="0.92" stroke="{PALETTE["paper"]}" stroke-width="0.7"/>')

        i_1910 = 1910 - 1844
        band_mid_1910[k] = (cum_bottom[i_1910] + cum_top[i_1910]) / 2.0, vals[i_1910]
        band_end_2026[k] = (cum_bottom[-1] + cum_top[-1]) / 2.0, raw_shares[k][-1]
        cum_bottom = cum_top

    # Y-axis gridlines & labels
    for pct in (0, 20, 40, 60, 80, 100):
        yy = y_of(pct)
        svg.append(f'<line x1="{cx0}" y1="{yy:.1f}" x2="{cx1}" y2="{yy:.1f}" stroke="{PALETTE["paper"]}" stroke-opacity="0.35" stroke-width="1"/>')
        svg.append(f'<text x="{cx0-10}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{pct}%</text>')

    # X-axis ticks every 10 years (skip 2020 label so 2026 sits cleanly)
    svg.append(f'<line x1="{cx0}" y1="{cy1}" x2="{cx1}" y2="{cy1}" stroke="{PALETTE["rule"]}" stroke-width="1.5"/>')
    for yr in range(1850, 2030, 10):
        if yr > 2026:
            continue
        xx = x_of(yr)
        svg.append(f'<line x1="{xx:.1f}" y1="{cy1}" x2="{xx:.1f}" y2="{cy1+6}" stroke="{PALETTE["rule"]}" stroke-width="1.2"/>')
        if yr != 2020:
            svg.append(f'<text x="{xx:.1f}" y="{cy1+21}" text-anchor="middle" class="axis-lbl">{yr}</text>')
    svg.append(f'<line x1="{x_of(2026):.1f}" y1="{cy1}" x2="{x_of(2026):.1f}" y2="{cy1+6}" stroke="{PALETTE["burgundy"]}" stroke-width="1.5"/>')
    svg.append(f'<text x="{x_of(2026):.1f}" y="{cy1+21}" text-anchor="middle" class="axis-lbl" style="font-weight:700; fill:{PALETTE["burgundy"]};">2026</text>')

    # Direct in-chart labels where bands are wide & clear
    in_chart_labels = [
        (1928, 18.0, "APPAREL, DRAPERY & FOOTWEAR", "Peaked at 41% of street (1938) · Extinct (0%) by 2018", "#FFFFFF"),
        (1858, 32.0, "CRAFT & HARDWARE", "Saddlers, Ironmongers, Furnishers", "#FFF8EC"),
        (1884, 45.0, "FOOD & GROCERS", "21% in 1845 → 7% in 2026", "#1D1914"),
        (1955, 55.0, "SPECIALIST RETAIL & PRINT", "Booksellers, Jewellers, Radio/TV", "#FFFFFF"),
        (2007, 67.0, "DINING & FAST FOOD", "20% in 2026", "#1D1914"),
        (2004, 88.0, "PUBS, INNS, BARS & VENUES", "37% of active frontages in 2026", "#FFFFFF"),
    ]
    for lyr, lpct, lhead, lsub, lcol in in_chart_labels:
        lx, ly = x_of(lyr), y_of(lpct)
        svg.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:11.5px; font-weight:800; letter-spacing:0.6px; fill:{lcol};">{esc(lhead)}</text>')
        svg.append(f'<text x="{lx:.1f}" y="{ly+14:.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:10.2px; font-weight:600; fill:{lcol}; opacity:0.92;">{esc(lsub)}</text>')

    # Historical Watershed Vertical Markers along top of chart
    watersheds = [
        (1893, "1893 Widening"),
        (1938, "1938 Chain Tailors Peak"),
        (1972, "1972 Old Green Clearance"),
        (1988, "1988 McDonald's"),
        (2015, "2015 Friars Walk"),
    ]
    for i, (wyr, wlbl) in enumerate(watersheds):
        wx = x_of(wyr)
        wy_lbl = cy0 - 10 if i % 2 == 0 else cy0 - 25
        svg.append(f'<line x1="{wx:.1f}" y1="{wy_lbl+4}" x2="{wx:.1f}" y2="{cy1}" stroke="{PALETTE["ink"]}" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.55"/>')
        svg.append(f'<text x="{wx:.1f}" y="{wy_lbl}" text-anchor="middle" class="annot-sub" style="font-weight:700; fill:{PALETTE["ink"]};">{esc(wlbl)}</text>')

    # Right-side 2026 Breakdown Callout Labels (non-overlapping ranked slots for active 2026 sectors)
    active_2026 = []
    for k, short_lbl, color in SECTOR_STYLE:
        mid_pct, end_val = band_end_2026[k]
        if end_val >= 0.5:
            active_2026.append((y_of(mid_pct), short_lbl, end_val, color))
    active_2026.sort(key=lambda x: x[0])
    # Enforce minimum 22px vertical separation
    placed_ys = []
    for raw_y, slbl, val, col in active_2026:
        py = max(cy0 + 8, raw_y)
        if placed_ys and py - placed_ys[-1] < 23:
            py = placed_ys[-1] + 23
        placed_ys.append(py)
        svg.append(f'<line x1="{cx1+2}" y1="{raw_y:.1f}" x2="{cx1+16}" y2="{py:.1f}" stroke="{col}" stroke-width="1.5"/>')
        svg.append(f'<circle cx="{cx1+18}" cy="{py:.1f}" r="4" fill="{col}"/>')
        svg.append(f'<text x="{cx1+27}" y="{py+4:.1f}" style="font-family:{FONT_SANS}; font-size:11px; font-weight:700; fill:{PALETTE["ink"]};">{val:.0f}% {esc(slbl.split(",")[0])}</text>')

    # Bottom Legend (2 rows of 5 sectors) + Summary Insight Cards
    ly0 = 774
    svg.append(f'<rect x="46" y="{ly0}" width="{w-92}" height="122" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="64" y="{ly0+22}" class="axis-title">TRADE SECTOR LEGEND (ORDERED BOTTOM TO TOP IN CHART)</text>')
    for idx, (k, short_lbl, col) in enumerate(SECTOR_STYLE):
        row = idx // 5
        col_i = idx % 5
        lx = 64 + col_i * 256
        ly = ly0 + 44 + row * 28
        tot_py = sum(data["yearly"][str(y)]["sectors"][k] for y in range(1740, 2027))
        svg.append(f'<rect x="{lx}" y="{ly-11}" width="14" height="14" rx="2" fill="{col}"/>')
        svg.append(f'<text x="{lx+21}" y="{ly}" class="legend-lbl">{esc(short_lbl)} <tspan style="font-weight:400; fill:{PALETTE["ink_muted"]};">({tot_py:,})</tspan></text>')

    svg.append(f'<text x="64" y="{ly0+108}" class="annot-sub"><tspan style="font-weight:700; fill:{PALETTE["burgundy"]};">Note:</tspan> Numbers in parentheses show total recorded property-years (1744–2026). Percentage share excludes vacant, demolished, or unrecorded plots.</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Property & Trade Archive (287 years × 115 property columns). Dual-metric frontage share."))
    return "\n".join(svg)


# ==============================================================================
# INFOGRAPHIC 2: EXPANSION, PEAK & BULLDOZER (SHRINKAGE & VACANCY)
# ==============================================================================
def build_infographic_2(data):
    w, h = 1400, 900
    svg = [svg_header(w, h, "Expansion, Peak & Bulldozer: The Physical Shrinkage of High Street")]
    svg.append(masthead_block(
        w, "PLATE II · URBAN MORPHOLOGY & VACANCY",
        "Expansion, Peak & Bulldozer: The Shrinking High Street",
        "Active commercial frontages vs. cumulative demolished plots (top) and true commercial vacancy rate among surviving buildings (bottom), 1844–2026"
    ))

    years = list(range(1844, 2027))
    cx0, cx1 = 76, 1210
    cw = cx1 - cx0

    def x_of(yr):
        return cx0 + (yr - 1844) / (2026 - 1844) * cw

    # --- TOP PANEL: Stacked Plot Counts (0..115) ---
    ty0, ty1 = 165, 495
    th = ty1 - ty0
    max_plots = 120.0

    def y_top(cnt):
        return ty1 - (cnt / max_plots) * th

    svg.append(f'<text x="{cx0}" y="{ty0-14}" class="sec-head">A. Physical Stock of High Street: Active Shops, Vacancies &amp; Permanently Cleared Plots</text>')

    for cnt in (0, 25, 50, 75, 100):
        yy = y_top(cnt)
        svg.append(f'<line x1="{cx0}" y1="{yy:.1f}" x2="{cx1}" y2="{yy:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        svg.append(f'<text x="{cx0-10}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{cnt}</text>')

    # Series: Active, Vacant, Rebuilding+MarketRes, Demolished
    s_active = [data["yearly"][str(y)]["active_plots"] for y in years]
    s_vacant = [data["yearly"][str(y)]["vacant"] for y in years]
    s_other  = [data["yearly"][str(y)]["rebuilding"] + data["yearly"][str(y)]["market_res"] for y in years]
    s_demol  = [data["yearly"][str(y)]["demolished"] for y in years]

    layers = [
        (s_active, "#274059", "1.0", "Active Trading Plots"),
        (s_vacant, "#D94E3B", "0.95", "Vacant / To Let"),
        (s_other,  "#C89632", "0.9", "Rebuilding / Market / Apartments"),
        (s_demol,  "url(#diagHatch)", "1.0", "Permanently Demolished Plots"),
    ]

    cum_b = [0.0] * len(years)
    for vals, fill_c, opac, lbl in layers:
        cum_t = [b + v for b, v in zip(cum_b, vals)]
        top_pts = [f"{x_of(yr):.1f},{y_top(t):.1f}" for yr, t in zip(years, cum_t)]
        bot_pts = [f"{x_of(yr):.1f},{y_top(b):.1f}" for yr, b in reversed(list(zip(years, cum_b)))]
        stroke_c = "#8C806E" if "url" in fill_c else PALETTE["paper"]
        svg.append(f'<polygon points="{" ".join(top_pts + bot_pts)}" fill="{fill_c}" fill-opacity="{opac}" stroke="{stroke_c}" stroke-width="0.7"/>')
        cum_b = cum_t

    svg.append(f'<line x1="{cx0}" y1="{ty1}" x2="{cx1}" y2="{ty1}" stroke="{PALETTE["rule"]}" stroke-width="1.5"/>')

    # Key annotations on Top Panel
    # 1. Edwardian Peak (1906: 93 active shops)
    px_peak, py_peak = x_of(1906), y_top(93)
    svg.append(f'<circle cx="{px_peak:.1f}" cy="{py_peak:.1f}" r="5" fill="{PALETTE["burgundy"]}" stroke="#FFF" stroke-width="1.5"/>')
    svg.append(f'<text x="{px_peak:.1f}" y="{py_peak-22:.1f}" text-anchor="middle" class="annot-title">EDWARDIAN PEAK (1906–08)</text>')
    svg.append(f'<text x="{px_peak:.1f}" y="{py_peak-8:.1f}" text-anchor="middle" class="annot-sub">93 active shops trading simultaneously</text>')

    # 2. 1935 Shaftesbury St clearance
    px_35 = x_of(1935)
    svg.append(f'<line x1="{px_35:.1f}" y1="{ty0+15}" x2="{px_35:.1f}" y2="{ty1}" stroke="{PALETTE["burgundy"]}" stroke-dasharray="4,3" stroke-width="1.2"/>')
    svg.append(f'<text x="{px_35+6:.1f}" y="{ty0+28}" class="annot-title" style="fill:{PALETTE["burgundy"]};">1935: Nos.71–77 Cleared</text>')
    svg.append(f'<text x="{px_35+6:.1f}" y="{ty0+41}" class="annot-sub">Shaftesbury St widening</text>')

    # 3. 1972 Old Green Clearance
    px_72 = x_of(1972)
    svg.append(f'<line x1="{px_72:.1f}" y1="{ty0+15}" x2="{px_72:.1f}" y2="{ty1}" stroke="{PALETTE["burgundy"]}" stroke-width="1.8"/>')
    svg.append(f'<text x="{px_72+8:.1f}" y="{ty0+28}" class="annot-title" style="fill:{PALETTE["burgundy"]};">1971–72: OLD GREEN BULLDOZER</text>')
    svg.append(f'<text x="{px_72+8:.1f}" y="{ty0+41}" class="annot-sub">21 plots demolished (Nos.3–7, 63–70, 78–84)</text>')

    # In-area labels
    svg.append(f'<text x="{x_of(1915):.1f}" y="{y_top(42):.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:13px; font-weight:800; fill:#FFF; letter-spacing:1px;">ACTIVE COMMERCIAL FRONTAGES</text>')
    svg.append(f'<text x="{x_of(2000):.1f}" y="{y_top(74):.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:11.5px; font-weight:800; fill:{PALETTE["ink"]};">32 HISTORIC PLOTS ERASED BY CLEARANCES</text>')

    # Right-side KPI cards next to Top Panel
    kx = 1228
    kpis = [
        ("93", "Peak Active Frontages", "Recorded in 1906–1908", "#274059"),
        ("32", "Plots Lost to Clearances", "1893, 1935, 1947 & 1972", "#7C1F16"),
        ("41", "Active Frontages Today", "+ 14 Vacant plots in 2026", "#1B5742"),
    ]
    for idx, (num, kh, ks, kcol) in enumerate(kpis):
        ky = ty0 + idx * 112
        svg.append(f'<rect x="{kx}" y="{ky}" width="126" height="98" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<rect x="{kx}" y="{ky}" width="5" height="98" rx="2" fill="{kcol}"/>')
        svg.append(f'<text x="{kx+16}" y="{ky+36}" style="font-family:{FONT_SERIF}; font-size:28px; font-weight:800; fill:{kcol};">{num}</text>')
        svg.append(f'<text x="{kx+16}" y="{ky+57}" style="font-family:{FONT_SANS}; font-size:10.5px; font-weight:700; fill:{PALETTE["ink"]};">{esc(kh)}</text>')
        svg.append(f'<text x="{kx+16}" y="{ky+73}" style="font-family:{FONT_SANS}; font-size:9.8px; fill:{PALETTE["ink_muted"]};">{esc(ks)}</text>')

    # Legend for Top Panel
    leg_items = [
        ("#274059", "Active Commercial Plots"),
        ("#D94E3B", "Vacant / Void / To Let"),
        ("#C89632", "Rebuilding / Market / Residential"),
        ("url(#diagHatch)", "Permanently Demolished Plots"),
    ]
    for idx, (col, lbl) in enumerate(leg_items):
        lx = cx0 + idx * 275
        ly = ty1 + 24
        svg.append(f'<rect x="{lx}" y="{ly-11}" width="16" height="13" rx="2" fill="{col}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<text x="{lx+22}" y="{ly}" class="legend-lbl">{esc(lbl)}</text>')

    # --- BOTTOM PANEL: True Vacancy Rate (% of surviving commercial stock) ---
    by0, by1 = 575, 790
    bh = by1 - by0
    max_vac = 30.0

    def y_bot(pct):
        return by1 - (pct / max_vac) * bh

    svg.append(f'<text x="{cx0}" y="{by0-14}" class="sec-head">B. True Commercial Vacancy Rate (% of Surviving Commercial Plots Standing Empty)</text>')

    for pct in (0, 10, 20, 30):
        yy = y_bot(pct)
        svg.append(f'<line x1="{cx0}" y1="{yy:.1f}" x2="{cx1}" y2="{yy:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        svg.append(f'<text x="{cx0-10}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{pct}%</text>')

    vac_pcts = []
    for y in years:
        yd = data["yearly"][str(y)]
        denom = yd["active_plots"] + yd["vacant"]
        vp = 100.0 * yd["vacant"] / denom if denom > 0 else 0.0
        vac_pcts.append(vp)

    area_pts = [f"{x_of(1844):.1f},{by1:.1f}"] + [f"{x_of(yr):.1f},{y_bot(vp):.1f}" for yr, vp in zip(years, vac_pcts)] + [f"{x_of(2026):.1f},{by1:.1f}"]
    line_pts = [f"{x_of(yr):.1f},{y_bot(vp):.1f}" for yr, vp in zip(years, vac_pcts)]
    svg.append(f'<polygon points="{" ".join(area_pts)}" fill="url(#vacantHatch)" stroke="none"/>')
    svg.append(f'<polyline points="{" ".join(line_pts)}" fill="none" stroke="#C43B2B" stroke-width="2.3"/>')
    svg.append(f'<line x1="{cx0}" y1="{by1}" x2="{cx1}" y2="{by1}" stroke="{PALETTE["rule"]}" stroke-width="1.5"/>')

    for yr in range(1850, 2030, 10):
        if yr > 2026:
            continue
        xx = x_of(yr)
        svg.append(f'<line x1="{xx:.1f}" y1="{by1}" x2="{xx:.1f}" y2="{by1+6}" stroke="{PALETTE["rule"]}" stroke-width="1.2"/>')
        if yr != 2020:
            svg.append(f'<text x="{xx:.1f}" y="{by1+21}" text-anchor="middle" class="axis-lbl">{yr}</text>')
    svg.append(f'<line x1="{x_of(2026):.1f}" y1="{by1}" x2="{x_of(2026):.1f}" y2="{by1+6}" stroke="{PALETTE["burgundy"]}" stroke-width="1.5"/>')
    svg.append(f'<text x="{x_of(2026):.1f}" y="{by1+21}" text-anchor="middle" class="axis-lbl" style="font-weight:700; fill:{PALETTE["burgundy"]};">2026</text>')

    # Vacancy Callouts (computed dynamically with pill backgrounds for clarity)
    p90_val = max(vac_pcts[1990-1844:1998-1844])
    p90_yr = 1990 + vac_pcts[1990-1844:1998-1844].index(p90_val)
    p25_val = vac_pcts[2025-1844]

    # 1. Pre-1970 average
    vx1, vy1 = x_of(1910), y_bot(vac_pcts[1910-1844])
    svg.append(f'<circle cx="{vx1:.1f}" cy="{vy1:.1f}" r="4" fill="#C43B2B" stroke="#FFF" stroke-width="1.3"/>')
    svg.append(f'<text x="{vx1:.1f}" y="{vy1-16:.1f}" text-anchor="middle" class="annot-title" style="fill:#9E2518;">1844–1969 Avg: 1.1% vacancy</text>')

    # 2. 1990s peak
    vx2, vy2 = x_of(p90_yr), y_bot(p90_val)
    svg.append(f'<circle cx="{vx2:.1f}" cy="{vy2:.1f}" r="4.2" fill="#C43B2B" stroke="#FFF" stroke-width="1.3"/>')
    svg.append(f'<text x="{vx2-6:.1f}" y="{vy2-10:.1f}" text-anchor="end" class="annot-title" style="fill:#9E2518;">{p90_yr} Peak: {p90_val:.1f}%</text>')

    # 3. 2003 Nightlife recovery trough (with cream pill background)
    vx3, vy3 = x_of(2003), y_bot(vac_pcts[2003-1844])
    svg.append(f'<circle cx="{vx3:.1f}" cy="{vy3:.1f}" r="4" fill="#1B5742" stroke="#FFF" stroke-width="1.3"/>')
    svg.append(f'<rect x="{vx3-78:.1f}" y="{vy3-56:.1f}" width="156" height="20" rx="3" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<line x1="{vx3:.1f}" y1="{vy3-36:.1f}" x2="{vx3:.1f}" y2="{vy3-5:.1f}" stroke="#1B5742" stroke-width="1.2"/>')
    svg.append(f'<text x="{vx3:.1f}" y="{vy3-42:.1f}" text-anchor="middle" class="annot-title" style="fill:#1B5742;">2003 Nightlife Boom: {vac_pcts[2003-1844]:.0f}%</text>')

    # 4. 2025/2026 Peak positioned cleanly to the left of the 2025 spike
    vx4, vy4 = x_of(2025), y_bot(p25_val)
    vx5, vy5 = x_of(2026), y_bot(vac_pcts[-1])
    svg.append(f'<circle cx="{vx4:.1f}" cy="{vy4:.1f}" r="4" fill="#C43B2B" stroke="#FFF" stroke-width="1.3"/>')
    svg.append(f'<circle cx="{vx5:.1f}" cy="{vy5:.1f}" r="4" fill="#C43B2B" stroke="#FFF" stroke-width="1.3"/>')
    svg.append(f'<text x="{vx4-10:.1f}" y="{vy4+4:.1f}" text-anchor="end" class="annot-title" style="fill:#9E2518;">2025: {p25_val:.1f}% · 2026: {vac_pcts[-1]:.1f}% (14 plots)</text>')

    # Explanation card bottom right
    svg.append(f'<rect x="{kx}" y="{by0}" width="126" height="{bh}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{kx+12}" y="{by0+22}" class="annot-title" style="fill:{PALETTE["burgundy"]};">WHY THIS</text>')
    svg.append(f'<text x="{kx+12}" y="{by0+36}" class="annot-title" style="fill:{PALETTE["burgundy"]};">MATTERS</text>')
    note_lines = ["Counting blank CSV", "cells mistakes", "bulldozed blocks", "for empty shops.", "", "Measuring against", "surviving plots", "reveals the true", "post-1970 & 2020s", "vacancy waves."]
    for nl_i, nl in enumerate(note_lines):
        svg.append(f'<text x="{kx+12}" y="{by0+58+nl_i*14}" style="font-family:{FONT_SANS}; font-size:10px; fill:{PALETTE["ink_muted"]};">{esc(nl)}</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive. Vacancy rate = Vacant/To Let plots ÷ (Active Commercial + Vacant plots) in each year."))
    return "\n".join(svg)


# ==============================================================================
# INFOGRAPHIC 3: RISE & EXTINCTION OF EVERYDAY TRADES (12 SMALL MULTIPLES)
# ==============================================================================
def build_infographic_3(data):
    w, h = 1400, 1000
    svg = [svg_header(w, h, "The Rise & Extinction of Everyday Trades (1844–2026)")]
    svg.append(masthead_block(
        w, "PLATE III · TRADE TRAJECTORIES",
        "The Rise & Extinction of Everyday High Street Trades",
        "Active ground-floor frontages across twelve bellwether trades (1844–2026), showing peak year and 2026 survival status"
    ))

    years = list(range(1844, 2027))

    # Define 12 bellwether panels combining specific subtrades
    panels = [
        ("1. Saddlers, Curriers & Coachbuilders", ["Saddler, Currier & Leather/Coach"], "#A65A2A", "Horse-drawn era craft"),
        ("2. Boot & Shoemakers / Footwear", ["Boot & Shoemaker / Footwear"], "#7C1F16", "Up to 8 ground-floor shoe shops at once"),
        ("3. Tailors & Menswear Outfitters", ["Tailor, Clothier & Menswear"], "#8F291E", "Burton's, Masters, Hodges"),
        ("4. Drapers, Milliners & Fashion", ["Draper, Milliner & Fashion"], "#B03E30", "178 years of continuous trade"),
        ("5. Grocers, Tea & Provision Stores", ["Grocer, Tea & Provisions"], "#C89632", "Napper's, Cordey's, Maypole"),
        ("6. Butchers & Fishmongers", ["Butcher & Meat Purveyor", "Fishmonger & Poulterer"], "#B07B22", "Fennell, Duckham, Mac Fisheries"),
        ("7. Ironmongers, Tools & Furnishers", ["Ironmonger, Hardware, Trade & Seed", "Furniture, China, Antiques & Sewing"], "#8C5832", "Arnold, Hall Tools, Wallace & Jones"),
        ("8. Booksellers, Stationers & News", ["Bookseller, Stationer, News & Cards"], "#2E6B6E", "Noah's Ark, Joyce, W.H. Smith"),
        ("9. Jewellers, Watchmakers & Radio/TV", ["Jeweller & Watchmaker", "Music, Radio, TV & Electronics"], "#3B7A7D", "Latch, Samuel, Max Stone, Gamlins"),
        ("10. Banks, Solicitors & Agencies", ["Bank & Building Society", "Solicitor & Legal", "Auctioneer & Estate Agent", "Employment & Recruitment Agency"], "#274059", "NatWest, Lloyds, Careers Wales"),
        ("11. Pubs, Inns, Bars & Music Venues", ["Pub, Inn, Hotel, Bar & Venue", "Wine & Spirit Merchant"], "#1B5742", "Coaching inns to Le Pub & Corn Exch."),
        ("12. Cafes, Fast Food, Salons & Betting", ["Cafe, Dining Room & Restaurant", "Fast Food, Milk Bar & Takeaway", "Hairdresser, Barber & Beauty", "Charity & Secondhand Shop", "Betting & Bookmaker", "Amusements & Billiards"], "#C86446", "The modern High Street economy"),
    ]

    cols_n, rows_n = 3, 4
    gx0, gy0 = 48, 146
    card_w, card_h = 418, 186
    gap_x, gap_y = 25, 18

    for idx, (ptitle, subs, pcol, pnote) in enumerate(panels):
        r_i = idx // cols_n
        c_i = idx % cols_n
        x0 = gx0 + c_i * (card_w + gap_x)
        y0 = gy0 + r_i * (card_h + gap_y)

        svg.append(f'<rect x="{x0}" y="{y0}" width="{card_w}" height="{card_h}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')

        # Compute series
        series = []
        for yr in years:
            st_map = data["yearly"][str(yr)]["subtrades"]
            series.append(sum(st_map.get(s, 0) for s in subs))

        peak_val = max(series)
        peak_yr = years[series.index(peak_val)]
        cur_val = series[-1]
        # Find last active year if extinct
        active_yrs = [yr for yr, v in zip(years, series) if v > 0]
        last_yr = active_yrs[-1] if active_yrs else 1844

        # Header inside card
        svg.append(f'<text x="{x0+14}" y="{y0+22}" style="font-family:{FONT_SERIF}; font-size:14px; font-weight:700; fill:{PALETTE["ink"]};">{esc(ptitle)}</text>')
        svg.append(f'<text x="{x0+14}" y="{y0+38}" style="font-family:{FONT_SANS}; font-size:10.5px; fill:{PALETTE["ink_muted"]};">{esc(pnote)}</text>')

        # Status badge top-right
        if cur_val == 0:
            badge_bg, badge_fg, badge_txt = "#F3DFDC", "#7C1F16", f"EXTINCT ({last_yr})"
        else:
            unit_w = "PLOT" if cur_val == 1 else "PLOTS"
            badge_bg, badge_fg, badge_txt = "#DFECE4", "#1B5742", f"2026: {cur_val} {unit_w}"
        svg.append(f'<rect x="{x0+card_w-112}" y="{y0+10}" width="100" height="20" rx="3" fill="{badge_bg}"/>')
        svg.append(f'<text x="{x0+card_w-62}" y="{y0+24}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9.8px; font-weight:700; fill:{badge_fg};">{esc(badge_txt)}</text>')

        # Plot area inside card
        px0, px1 = x0 + 32, x0 + card_w - 16
        py0, py1 = y0 + 58, y0 + card_h - 26
        pw, ph = px1 - px0, py1 - py0
        y_max = max(8, math.ceil(peak_val * 1.18))

        def cx(yr):
            return px0 + (yr - 1844) / (2026 - 1844) * pw

        def cy(v):
            return py1 - (v / y_max) * ph

        # Mid gridline & baseline
        mid_v = y_max // 2
        svg.append(f'<line x1="{px0}" y1="{cy(mid_v):.1f}" x2="{px1}" y2="{cy(mid_v):.1f}" stroke="{PALETTE["grid"]}" stroke-dasharray="2,2"/>')
        svg.append(f'<text x="{px0-5}" y="{cy(mid_v)+3.5:.1f}" text-anchor="end" style="font-family:{FONT_MONO}; font-size:9.5px; fill:{PALETTE["ink_faint"]};">{mid_v}</text>')
        svg.append(f'<text x="{px0-5}" y="{py1+3.5:.1f}" text-anchor="end" style="font-family:{FONT_MONO}; font-size:9.5px; fill:{PALETTE["ink_faint"]};">0</text>')

        # 1972 reference tick
        x72 = cx(1972)
        svg.append(f'<line x1="{x72:.1f}" y1="{py0}" x2="{x72:.1f}" y2="{py1}" stroke="{PALETTE["rule_light"]}" stroke-dasharray="2,2"/>')

        sm = rolling_avg(series, radius=1)
        sm[0], sm[-1] = series[0], series[-1]
        apts = [f"{cx(1844):.1f},{py1:.1f}"] + [f"{cx(yr):.1f},{cy(v):.1f}" for yr, v in zip(years, sm)] + [f"{cx(2026):.1f},{py1:.1f}"]
        lpts = [f"{cx(yr):.1f},{cy(v):.1f}" for yr, v in zip(years, sm)]
        svg.append(f'<polygon points="{" ".join(apts)}" fill="{pcol}" fill-opacity="0.24"/>')
        svg.append(f'<polyline points="{" ".join(lpts)}" fill="none" stroke="{pcol}" stroke-width="2"/>')
        svg.append(f'<line x1="{px0}" y1="{py1}" x2="{px1}" y2="{py1}" stroke="{PALETTE["rule"]}" stroke-width="1"/>')

        # Peak dot & label (check local window so plateau neighbors don't touch text)
        p_idx = peak_yr - 1844
        pkx, pky = cx(peak_yr), cy(sm[p_idx])
        local_min_y = min(cy(sm[j]) for j in range(max(0, p_idx - 12), min(len(sm), p_idx + 13)))
        svg.append(f'<circle cx="{pkx:.1f}" cy="{pky:.1f}" r="3.5" fill="{pcol}" stroke="#FFF" stroke-width="1"/>')
        anch = "start" if peak_yr < 1900 else ("end" if peak_yr > 1975 else "middle")
        dx = 5 if anch == "start" else (-5 if anch == "end" else 0)
        svg.append(f'<text x="{pkx+dx:.1f}" y="{max(py0+7, local_min_y-7):.1f}" text-anchor="{anch}" style="font-family:{FONT_SANS}; font-size:10px; font-weight:700; fill:{pcol};">Peak: {peak_val} ({peak_yr})</text>')

        # X-axis labels
        for xyr in (1850, 1910, 1972, 2026):
            svg.append(f'<text x="{cx(xyr):.1f}" y="{py1+14}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9.5px; fill:{PALETTE["ink_muted"]};">{xyr}</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive. Vertical dashed guide in each panel marks the 1972 Old Green clearance. 3-yr smoothed curve."))
    return "\n".join(svg)


# ==============================================================================
# INFOGRAPHIC 4: DOOR-BY-DOOR STRIP MAP (1850 · 1910 · 1960 · 2026)
# ==============================================================================
def build_infographic_4(data):
    w, h = 1400, 1148
    svg = [svg_header(w, h, "Door-by-Door: Four Eras of Newport High Street (1850–2026)")]
    svg.append(masthead_block(
        w, "PLATE IV · SPATIAL ANATOMY OF THE STREET",
        "Door-by-Door: Four Eras of Newport High Street (1850–2026)",
        "Every recorded property plot colour-coded by ground-floor trade across four benchmark years (1850, 1910, 1960, 2026), showing intersecting lanes and demolished ends"
    ))

    snap_years = ["1850", "1910", "1960", "2026"]

    def cell_fill(sec):
        if sec in SECTOR_COLOR:
            return SECTOR_COLOR[sec]
        return STATE_COLORS.get(sec, "#EFE7D6")

    def draw_side_panel(panel_y, side_key, panel_title, direction_note, callouts):
        cols_meta = [c for c in data["column_metadata"] if c["side"] == side_key]
        n_cols = len(cols_meta)

        svg.append(f'<rect x="46" y="{panel_y}" width="{w-92}" height="418" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<text x="64" y="{panel_y+26}" class="sec-head">{esc(panel_title)}</text>')
        svg.append(f'<text x="{w-64}" y="{panel_y+26}" text-anchor="end" class="annot-sub" style="font-weight:700; fill:{PALETTE["brass"]};">{esc(direction_note)}</text>')

        # Compute X layout with clear gaps for intersecting streets/arcades
        x_start, x_end = 122, w - 66
        avail_w = x_end - x_start
        n_gaps = sum(1 for c in cols_meta[:-1] if c["landmark_after"])
        gap_px = 9.0
        cell_w = (avail_w - n_gaps * gap_px) / n_cols

        col_x = []
        cur_x = x_start
        gap_positions = []
        for idx, c in enumerate(cols_meta):
            col_x.append(cur_x)
            cur_x += cell_w
            if idx < n_cols - 1 and c["landmark_after"]:
                gap_positions.append((cur_x + gap_px / 2.0, c["landmark_after"]))
                cur_x += gap_px

        # Draw address numbers header (every main integer number or non-overlapping slot)
        addr_y = panel_y + 91
        last_lbl_x = -999
        for idx, c in enumerate(cols_meta):
            cx = col_x[idx] + cell_w / 2.0
            short_a = c["address"].replace("No. ", "").replace("Nat. Provincial Bank", "NPB").replace("Prince's Chambers", "PC")
            if cx - last_lbl_x >= 17 or short_a in ("1", "33", "NPB", "84"):
                svg.append(f'<text x="{cx:.1f}" y="{addr_y}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9px; font-weight:600; fill:{PALETTE["ink_muted"]};">{esc(short_a)}</text>')
                last_lbl_x = cx

        # Draw intersecting street vertical markers with dead-center vertical leader stems & downward triangles
        band_top = panel_y + 100
        band_bot = panel_y + 336
        placed_tiers = []  # list of (x_left, x_right, tier)
        for gx, glbl in gap_positions:
            est_half_w = len(glbl) * 2.9 + 6
            chosen_tier = 0
            for tier_try in (0, 1, 2):
                conflict = any(t == tier_try and not (gx + est_half_w < xl - 6 or gx - est_half_w > xr + 6)
                               for xl, xr, t in placed_tiers)
                if not conflict:
                    chosen_tier = tier_try
                    break
            placed_tiers.append((gx - est_half_w, gx + est_half_w, chosen_tier))
            gy_lbl = panel_y + 46 + chosen_tier * 13.5

            # Dashed divider through the 4 benchmark bands
            svg.append(f'<line x1="{gx:.1f}" y1="{band_top-6}" x2="{gx:.1f}" y2="{band_bot+6}" stroke="{PALETTE["burgundy"]}" stroke-width="1.2" stroke-dasharray="2.5,2"/>')
            # Solid thin leader stem from centered text straight down to centered triangle above the gap
            tri_y = panel_y + 77
            svg.append(f'<line x1="{gx:.1f}" y1="{gy_lbl+3:.1f}" x2="{gx:.1f}" y2="{tri_y:.1f}" stroke="{PALETTE["burgundy"]}" stroke-width="1" stroke-opacity="0.75"/>')
            svg.append(f'<polygon points="{gx-3.2:.1f},{tri_y:.1f} {gx+3.2:.1f},{tri_y:.1f} {gx:.1f},{tri_y+5.2:.1f}" fill="{PALETTE["burgundy"]}"/>')
            svg.append(f'<text x="{gx:.1f}" y="{gy_lbl:.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:9.2px; font-weight:700; fill:{PALETTE["burgundy"]};">{esc(glbl)}</text>')

        # Draw 4 benchmark year rows
        row_h = 46
        row_gap = 14
        for r_i, syr in enumerate(snap_years):
            ry = band_top + r_i * (row_h + row_gap)
            svg.append(f'<text x="110" y="{ry + row_h/2 + 5:.1f}" text-anchor="end" style="font-family:{FONT_SERIF}; font-size:15px; font-weight:800; fill:{PALETTE["ink"]};">{syr}</text>')

            snap_map = {item["address"]: item for item in data["snapshots"][syr] if item["side"] == side_key}
            for idx, c in enumerate(cols_meta):
                item = snap_map.get(c["address"])
                sec = item["sector"] if item else "Blank"
                fill = "url(#diagHatch)" if sec == "Demolished" else cell_fill(sec)
                stroke = "#B8AE9C" if sec in ("Blank", "Unknown", "Demolished") else PALETTE["paper_card"]
                svg.append(f'<rect x="{col_x[idx]:.1f}" y="{ry}" width="{max(1.0, cell_w-0.8):.1f}" height="{row_h}" rx="1.5" fill="{fill}" stroke="{stroke}" stroke-width="0.7"/>')
                if sec == "Vacant":
                    svg.append(f'<circle cx="{col_x[idx]+cell_w/2:.1f}" cy="{ry+row_h/2:.1f}" r="2.2" fill="#FFF"/>')

        # Bottom landmark callouts positioned in 5 evenly-spaced non-overlapping columns with angled leader lines
        callout_y = panel_y + 368
        slot_w = (w - 136) / max(1, len(callouts))
        for c_idx, (addr_target, c_title, c_sub) in enumerate(callouts):
            t_indices = [idx for idx, c in enumerate(cols_meta) if c["address"] == addr_target]
            if not t_indices:
                continue
            tx = col_x[t_indices[0]] + cell_w / 2.0
            slot_cx = 68 + (c_idx + 0.5) * slot_w
            svg.append(f'<polyline points="{tx:.1f},{band_bot+3} {tx:.1f},{band_bot+12} {slot_cx:.1f},{callout_y-14}" fill="none" stroke="{PALETTE["ink_muted"]}" stroke-width="1"/>')
            svg.append(f'<circle cx="{tx:.1f}" cy="{band_bot+3}" r="2.5" fill="{PALETTE["burgundy"]}"/>')
            svg.append(f'<text x="{slot_cx:.1f}" y="{callout_y}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:10.5px; font-weight:700; fill:{PALETTE["ink"]};">{esc(c_title)}</text>')
            svg.append(f'<text x="{slot_cx:.1f}" y="{callout_y+13}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:9.6px; fill:{PALETTE["ink_muted"]};">{esc(c_sub)}</text>')

    draw_side_panel(
        142, "East",
        "East Side — “Left Side Down from Newport Bridge” (Nos. 1 to 33)",
        "NORTH (Newport Bridge / Old Green)  ───►  SOUTH (Westgate / Commercial St)",
        [
            ("No. 1", "Nos. 1–7: Vanished North End", "Heathcock & Old Green cleared 1894 / 1972"),
            ("No. 9", "Nos. 7-8 to 10: Historic Inns", "King's Head, Carpenters Arms & McCann's"),
            ("No. 15", "Nos. 14–15: Argus → Le Pub", "72 yrs press HQ, now grassroots music venue"),
            ("No. 23", "Nos. 22–25: Market Frontage", "Bunch of Grapes → Burton's → Tiny Rebel → BBQ"),
            ("No. 31", "Nos. 30–33: South Corner", "Hodges & Watches of Switz. → Greggs & Optic Shop"),
        ]
    )

    draw_side_panel(
        576, "West",
        "West Side — “Left Side Up from Bridge Street” (Nat. Provincial Bank & Nos. 34 to 84)",
        "SOUTH (Bridge St / Baneswell Corner)  ───►  NORTH (Shaftesbury St / Newport Castle)",
        [
            ("Nat. Provincial Bank", "NatWest & Nos. 35–35a", "Bank since 1865; Cordey's/W.H. Smith → McDonald's"),
            ("No. 42", "Nos. 39–44: Victorian Drapery Row", "Masters, Baker & Manhire → Stardust & Hogarths"),
            ("No. 53", "Nos. 53–55: Murenger & Hotels", "Ye Olde Murenger House, Tredegar Arms, Lloyds"),
            ("No. 61", "Nos. 60–62: GPO → Corn Exchange", "127 yrs Post Office → Nightclubs → Live Music (2025)"),
            ("No. 74", "Nos. 63–84: The Lost Quarter", "22 plots bulldozed in 1935 & 1972 road schemes"),
        ]
    )

    # Compact Master Color Key at bottom
    ky0 = 1010
    svg.append(f'<rect x="46" y="{ky0}" width="{w-92}" height="76" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    all_keys = [(s, c) for _, s, c in SECTOR_STYLE] + [
        ("Vacant / To Let (•)", STATE_COLORS["Vacant"]),
        ("Market / Apartments", STATE_COLORS["Market/Residential"]),
        ("Demolished Block", "url(#diagHatch)"),
        ("Unrecorded / Pre-Build", STATE_COLORS["Blank"]),
    ]
    for idx, (klbl, kcol) in enumerate(all_keys):
        r_i = idx // 7
        c_i = idx % 7
        lx = 60 + c_i * 186
        ly = ky0 + 27 + r_i * 28
        svg.append(f'<rect x="{lx}" y="{ly-11}" width="14" height="14" rx="2" fill="{kcol}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<text x="{lx+19}" y="{ly}" style="font-family:{FONT_SANS}; font-size:10.5px; font-weight:600; fill:{PALETTE["ink"]};">{esc(klbl)}</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive. Plot sequence follows historic walk order along East and West sides."))
    return "\n".join(svg)


# ==============================================================================
# INFOGRAPHIC 5: THE CENTURIONS & STALWARTS (LONGEVITY TIMELINE)
# ==============================================================================
def build_infographic_5(data):
    w, h = 1400, 980
    svg = [svg_header(w, h, "The Centurions & Stalwarts of Newport High Street")]
    svg.append(masthead_block(
        w, "PLATE V · INSTITUTIONAL LONGEVITY",
        "The Centurions & Stalwarts of High Street (1744–2026)",
        "Twenty-six of the longest-running inns, merchants, banks, and modern anchors recorded on Newport High Street, ranked by active trading years"
    ))

    # Curate top 23 historic giants + 3 notable modern long-runners (Lloyds, McDonald's, Greggs)
    top_raw = data["top_longevity"]
    selected = list(top_raw[:24])
    extra_names = ["McDonald's", "Greggs"]
    for en in extra_names:
        for item in top_raw:
            if item["name"] == en and item not in selected:
                selected.append(item)
                break
    selected = selected[:26]

    cx0, cx1 = 365, 1188
    cy0 = 166
    row_h = 27.2
    cw = cx1 - cx0

    def x_of(yr):
        return cx0 + (yr - 1740) / (2026 - 1740) * cw

    # Vertical gridlines every 20 years (skip 2020 label so 2026 sits cleanly)
    for yr in range(1740, 2030, 20):
        xx = x_of(yr)
        svg.append(f'<line x1="{xx:.1f}" y1="{cy0-12}" x2="{xx:.1f}" y2="{cy0 + len(selected)*row_h + 4}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        if yr != 2020:
            svg.append(f'<text x="{xx:.1f}" y="{cy0-18}" text-anchor="middle" class="axis-lbl">{yr}</text>')
    x26 = x_of(2026)
    svg.append(f'<line x1="{x26:.1f}" y1="{cy0-12}" x2="{x26:.1f}" y2="{cy0 + len(selected)*row_h + 4}" stroke="{PALETTE["burgundy"]}" stroke-width="1.3"/>')
    svg.append(f'<text x="{x26:.1f}" y="{cy0-18}" text-anchor="middle" class="axis-lbl" style="font-weight:700; fill:{PALETTE["burgundy"]};">2026</text>')

    # 1972 Demolition reference line
    x72 = x_of(1972)
    svg.append(f'<line x1="{x72:.1f}" y1="{cy0-12}" x2="{x72:.1f}" y2="{cy0 + len(selected)*row_h + 4}" stroke="{PALETTE["burgundy"]}" stroke-dasharray="3,3" stroke-width="1.1"/>')

    for idx, item in enumerate(selected):
        ry = cy0 + idx * row_h
        if idx % 2 == 0:
            svg.append(f'<rect x="46" y="{ry-2}" width="{w-92}" height="{row_h}" fill="{PALETTE["paper_card"]}" fill-opacity="0.65"/>')

        col = SECTOR_COLOR.get(item["sector"], "#274059")
        still_open = item["end_year"] == 2026
        name_lbl = item["name"] + (" ★" if still_open else "")
        addr_lbl = ", ".join(item["addresses"][:2]) + ("…" if len(item["addresses"]) > 2 else "")

        # Rank & Name on left
        svg.append(f'<text x="54" y="{ry+17}" style="font-family:{FONT_MONO}; font-size:11px; fill:{PALETTE["ink_muted"]};">{idx+1:2d}.</text>')
        svg.append(f'<text x="82" y="{ry+17}" style="font-family:{FONT_SANS}; font-size:12px; font-weight:700; fill:{PALETTE["ink"]};">{esc(name_lbl)}</text>')

        # Span background bar (if span > active years, e.g. Carpenters Arms) + solid bar
        bx0 = x_of(item["start_year"])
        bx1 = max(bx0 + 4, x_of(item["end_year"]))
        svg.append(f'<rect x="{bx0:.1f}" y="{ry+5}" width="{bx1-bx0:.1f}" height="15" rx="3" fill="{col}" fill-opacity="0.9"/>')

        # Years & Address badge on right
        dur_txt = f"{item['total_years']} yrs ({item['start_year']}–{'Present' if still_open else item['end_year']})"
        svg.append(f'<text x="{cx1+10}" y="{ry+16.5}" style="font-family:{FONT_MONO}; font-size:10.5px; font-weight:600; fill:{PALETTE["ink"]};">{esc(dur_txt)}</text>')

        # Address tag just inside/left of bar if space permits
        if bx0 - cx0 > 55:
            svg.append(f'<text x="{bx0-6:.1f}" y="{ry+16}" text-anchor="end" style="font-family:{FONT_MONO}; font-size:9.5px; fill:{PALETTE["ink_muted"]};">{esc(addr_lbl)}</text>')
        else:
            svg.append(f'<text x="{bx0+6:.1f}" y="{ry+16}" style="font-family:{FONT_MONO}; font-size:9.5px; font-weight:700; fill:#FFF;">{esc(addr_lbl)}</text>')

    # Legend & Centurion Callout Box at bottom
    by0 = cy0 + len(selected) * row_h + 16
    svg.append(f'<rect x="46" y="{by0}" width="{w-92}" height="52" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="64" y="{by0+21}" class="annot-title"><tspan style="fill:{PALETTE["burgundy"]};">★ Trading in 2026</tspan>  ·  11 “Centurions” have logged 100+ active years on High Street (led by King’s Head Hotel at 260 years and The Greyhound at 181 years).</text>')
    svg.append(f'<text x="64" y="{by0+39}" class="annot-sub">Note: Carpenters Arms (No.9) spans 242 years (1785–2026); from 1873–1952 directories listed wine merchants John Dobell &amp; Co. on the frontage alongside the historic pub.</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive (1740–2026). Dashed red vertical line marks the 1972 Old Green demolition."))
    return "\n".join(svg)


# ==============================================================================
# INFOGRAPHIC 6: CHAINS, COMMERCIAL CHURN & GLIMPSES ABOVE THE SHOPFRONTS
# ==============================================================================
def build_infographic_6(data):
    w, h = 1400, 920
    svg = [svg_header(w, h, "Chains, Commercial Churn & Glimpses Above the Shopfronts")]
    svg.append(masthead_block(
        w, "PLATE VI · CHURN, CONSOLIDATION & UPPER-FLOOR VIGNETTES",
        "Chains, Commercial Churn & Glimpses Above the Shops",
        "Ground-floor decade survival rates (left), multi-plot store expansion (right), and incidental archival glimpses of named upper-floor “Chambers” (bottom)"
    ))

    # --- PANEL A (Top-Left): 10-Year Ground-Floor Business Survival Rate by Decade ---
    ax0, ay0, aw, ah = 46, 148, 635, 340
    svg.append(f'<rect x="{ax0}" y="{ay0}" width="{aw}" height="{ah}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{ax0+18}" y="{ay0+26}" class="sec-head">A. Ground-Floor Business Stability (10-Yr Survival)</text>')
    svg.append(f'<text x="{ax0+18}" y="{ay0+44}" class="annot-sub">% of ground-floor shops trading at a decade’s start still operating on High Street at decade’s end</text>')

    churn = data["decade_churn"]  # 18 decades: 1850s..2020s
    px0, px1 = ax0 + 48, ax0 + aw - 22
    py0, py1 = ay0 + 68, ay0 + ah - 40
    pw, ph = px1 - px0, py1 - py0

    for pct in (0, 25, 50, 75, 100):
        yy = py1 - (pct / 100.0) * ph
        svg.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1}" y2="{yy:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        svg.append(f'<text x="{px0-8}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{pct}%</text>')

    bw = pw / len(churn)
    for idx, d in enumerate(churn):
        bx = px0 + idx * bw + 3
        val = d["survival_rate_pct"]
        bh_bar = (val / 100.0) * ph
        by = py1 - bh_bar
        bcol = "#7C1F16" if val < 40 else ("#274059" if val >= 55 else "#9A7432")
        svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw-6:.1f}" height="{bh_bar:.1f}" rx="2" fill="{bcol}"/>')
        svg.append(f'<text x="{bx+(bw-6)/2:.1f}" y="{by-5:.1f}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9.2px; font-weight:700; fill:{bcol};">{val:.0f}%</text>')
        if idx % 2 == 0 or d["decade"] in ("1970s", "1990s", "2020s"):
            svg.append(f'<text x="{bx+(bw-6)/2:.1f}" y="{py1+16}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9.2px; fill:{PALETTE["ink_muted"]};">{d["decade"][:4]}</text>')

    svg.append(f'<line x1="{px0}" y1="{py1}" x2="{px1}" y2="{py1}" stroke="{PALETTE["rule"]}" stroke-width="1.2"/>')
    svg.append(f'<text x="{px0}" y="{ay0+ah-10}" class="annot-sub"><tspan style="font-weight:700; fill:#7C1F16;">1970s (31%) &amp; 1990s (35%):</tspan> Demolition shock and rapid pub/nightlife rebranding halved stability.</text>')

    # --- PANEL B (Top-Right): Multi-Plot Consolidation ---
    bx0, by0_p, bw_p, bh_p = 708, 148, 646, 340
    svg.append(f'<rect x="{bx0}" y="{by0_p}" width="{bw_p}" height="{bh_p}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{bx0+18}" y="{by0_p+26}" class="sec-head">B. Multi-Plot Consolidation (1844–2026)</text>')
    svg.append(f'<text x="{bx0+18}" y="{by0_p+44}" class="annot-sub">% of active ground-floor frontages occupied by stores/venues spanning 2 to 4 adjacent street numbers</text>')

    qx0, qx1 = bx0 + 48, bx0 + bw_p - 24
    qy0, qy1 = by0_p + 68, by0_p + bh_p - 40
    qw, qh = qx1 - qx0, qy1 - qy0

    years = list(range(1844, 2027))
    multi_pct = []
    for yr in years:
        yd = data["yearly"][str(yr)]
        tot = max(1, yd["active_plots"])
        multi_pct.append(100.0 * yd["plots_in_multi_plot_biz"] / tot)

    for pct in (0, 20, 40, 60):
        yy = qy1 - (pct / 65.0) * qh
        svg.append(f'<line x1="{qx0}" y1="{yy:.1f}" x2="{qx1}" y2="{yy:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        svg.append(f'<text x="{qx0-8}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{pct}%</text>')

    def qx(yr):
        return qx0 + (yr - 1844) / (2026 - 1844) * qw

    def qy(pct):
        return qy1 - (pct / 65.0) * qh

    sm_m = rolling_avg(multi_pct, radius=1)
    sm_m[0], sm_m[-1] = multi_pct[0], multi_pct[-1]
    apts = [f"{qx(1844):.1f},{qy1:.1f}"] + [f"{qx(yr):.1f},{qy(v):.1f}" for yr, v in zip(years, sm_m)] + [f"{qx(2026):.1f},{qy1:.1f}"]
    lpts = [f"{qx(yr):.1f},{qy(v):.1f}" for yr, v in zip(years, sm_m)]
    svg.append(f'<polygon points="{" ".join(apts)}" fill="#9A7432" fill-opacity="0.24"/>')
    svg.append(f'<polyline points="{" ".join(lpts)}" fill="none" stroke="#7C1F16" stroke-width="2.3"/>')
    svg.append(f'<line x1="{qx0}" y1="{qy1}" x2="{qx1}" y2="{qy1}" stroke="{PALETTE["rule"]}" stroke-width="1.2"/>')

    for yr in (1850, 1880, 1910, 1940, 1970, 2000, 2026):
        svg.append(f'<text x="{qx(yr):.1f}" y="{qy1+16}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9.5px; fill:{PALETTE["ink_muted"]};">{yr}</text>')

    m_notes = [
        (1850, sm_m[6], "1850: 4% (Single-front)", "start", -56),
        (1938, sm_m[1938-1844], "1938: 40% (Burton's, GPO, BHS)", "middle", -14),
        (2026, sm_m[-1], "2026: 56% (23 of 41 plots)", "end", -12),
    ]
    for myr, mval, mlbl, anch, dy in m_notes:
        svg.append(f'<circle cx="{qx(myr):.1f}" cy="{qy(mval):.1f}" r="4" fill="#7C1F16" stroke="#FFF" stroke-width="1.2"/>')
        svg.append(f'<text x="{qx(myr):.1f}" y="{qy(mval)+dy:.1f}" text-anchor="{anch}" class="annot-title" style="fill:#7C1F16;">{esc(mlbl)}</text>')

    svg.append(f'<text x="{qx0}" y="{by0_p+bh_p-10}" class="annot-sub">Today <tspan style="font-weight:700; fill:{PALETTE["ink"]};">28 ground-floor businesses</tspan> occupy 41 active plots (e.g., Low &amp; Slow 4 plots, Corn Exchange 3).</text>')

    # --- PANEL C (Bottom Full-Width): Qualitative Glimpses of Named Chambers & Corridors ---
    cy0_p, ch_p = 508, 344
    svg.append(f'<rect x="46" y="{cy0_p}" width="{w-92}" height="{ch_p}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="64" y="{cy0_p+28}" class="sec-head">C. Qualitative Glimpses Overhead: Named “Chambers” &amp; Arcade Corridors Noted in the Archive</text>')
    svg.append(f'<text x="64" y="{cy0_p+47}" class="annot-sub">Caveat: Because this survey focused on ground-floor shops, upper-floor suites were noted only incidentally and cannot be compared quantitatively over time</text>')

    chambers_Showcase = [
        ("Emlyn Chambers", "Above No. 38a", "Noted housing colliery furnishers, coal merchants, printers, photographers & investment firms"),
        ("Noah's Ark Corridor", "At No. 50", "Internal shopping corridor at Greenland's — included Newport's 1908 Marks & Spencer 1d Bazaar"),
        ("Mercantile & High St Chambers", "Above Nos. 51–52", "Commercial suites above Joyce & Sons booksellers, Willsons gowns & Shamrock Travel"),
        ("Griffin & Kelvin Chambers", "Above No. 27", "Directory glimpses of credit drapers, commission agents, bespoke tailors & estate agents"),
        ("Winchester Chambers", "Above No. 28", "Recorded housing engravers, dentists, architects, incorporated accountants & RAF Association"),
        ("Pembroke Chambers", "Above No. 30", "Suites above Cash & Co. / Hodges — dentists, surgical-appliance makers & Pearl Assurance"),
        ("Prince's Chambers", "Station Approach", "Side-approach chambers housing men's outfitters (Henry Cordy), tobacconists & travel agents"),
        ("Savoy Buildings", "At Nos. 58–59", "Housed HM Inspector of Taxes (Districts 1–3) & Inspector of Factories prior to GPO expansion"),
        ("Imperial Chambers", "Above No. 70", "Housed Star Brick & Tile Co., Star Athletic Club & dental practices (building cleared 1972)"),
        ("Queen's & King's Chambers", "Above Nos. 41 & 67", "Mid-century mentions of USDAW union, Fisons Fertilizers offices, insurance & sewing engineers"),
    ]

    for idx, (ch_name, ch_loc, ch_desc) in enumerate(chambers_Showcase):
        r_i = idx // 2
        c_i = idx % 2
        cx_c = 64 + c_i * 646
        cy_c = cy0_p + 66 + r_i * 53
        svg.append(f'<rect x="{cx_c}" y="{cy_c}" width="626" height="45" rx="3" fill="{PALETTE["paper"]}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<rect x="{cx_c}" y="{cy_c}" width="4" height="45" rx="2" fill="{PALETTE["brass"]}"/>')
        svg.append(f'<text x="{cx_c+14}" y="{cy_c+18}" style="font-family:{FONT_SERIF}; font-size:13px; font-weight:700; fill:{PALETTE["ink"]};">{esc(ch_name)} <tspan style="font-family:{FONT_MONO}; font-size:10.5px; font-weight:600; fill:{PALETTE["burgundy"]};">· {esc(ch_loc)}</tspan></text>')
        svg.append(f'<text x="{cx_c+14}" y="{cy_c+35}" style="font-family:{FONT_SANS}; font-size:10.8px; fill:{PALETTE["ink_muted"]};">{esc(ch_desc)}</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive. Panels A & B measure ground-floor shops strictly; Panel C illustrates incidentally recorded named chambers."))
    return "\n".join(svg)


def render_svg_to_png(svg_path: Path, png_path: Path, width: int, height: int):
    """Render SVG to crisp 2x Retina PNG using headless Google Chrome via temporary HTML wrapper."""
    wrapper_html = svg_path.parent / f"_tmp_{svg_path.stem}.html"
    svg_content = svg_path.read_text(encoding="utf-8")
    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Playfair+Display:wght@700;800;900&family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
  html, body {{ margin: 0; padding: 0; width: {width}px; height: {height}px; overflow: hidden; background: {PALETTE['paper']}; }}
  svg {{ display: block; width: {width}px; height: {height}px; }}
</style>
</head>
<body>
{svg_content}
</body>
</html>"""
    wrapper_html.write_text(html_doc, encoding="utf-8")

    # Add extra vertical height to window-size so Chrome headless scrollbar/chrome never clips bottom
    cmd = [
        CHROME_BIN,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={width},{height + 120}",
        f"--screenshot={png_path}",
        f"file://{wrapper_html}",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wrapper_html.unlink(missing_ok=True)

    # Exact crop to 2x target dimensions (width*2, height*2)
    with Image.open(png_path) as im:
        cropped = im.crop((0, 0, width * 2, height * 2))
        cropped.save(png_path, optimize=True)


def main():
    with open(STATS_PATH, encoding="utf-8") as f:
        data = json.load(f)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    specs = [
        ("01_changing_soul_1844_2026", 1400, 960, build_infographic_1),
        ("02_shrinking_street_and_vacancy", 1400, 900, build_infographic_2),
        ("03_rise_and_extinction_small_multiples", 1400, 1000, build_infographic_3),
        ("04_street_anatomy_strip_map", 1400, 1148, build_infographic_4),
        ("05_centurions_and_stalwarts", 1400, 980, build_infographic_5),
        ("06_churn_giants_and_chambers", 1400, 920, build_infographic_6),
    ]

    for stem, w, h, builder in specs:
        svg_str = builder(data)
        svg_path = OUT_DIR / f"{stem}.svg"
        png_path = OUT_DIR / f"{stem}.png"
        svg_path.write_text(svg_str, encoding="utf-8")
        render_svg_to_png(svg_path, png_path, w, h)
        print(f"✔ Generated {svg_path.name} and {png_path.name} ({w*2}×{h*2}px)")


if __name__ == "__main__":
    main()
