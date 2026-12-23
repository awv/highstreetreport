#!/usr/bin/env python3
"""
Generates Plate VII (Two Sides of High Street & Chameleon Plots) and
3 landscape social-media stat cards (1200x630 / 2400x1260 Retina) for Newport Cornucopia.
"""

import csv
import json
import re
import subprocess
from pathlib import Path
from PIL import Image
from generate_infographics import (
    PALETTE, FONT_SERIF, FONT_BODY, FONT_SANS, FONT_MONO,
    esc, svg_header, masthead_block, footer_block, render_svg_to_png, rolling_avg
)

REPO_DIR = Path("/Users/robgale/Documents/Newport High Street Report")
ROWS_CSV = REPO_DIR / "data" / "classified_plot_years.csv"
STATS_JSON = REPO_DIR / "data" / "summary_stats.json"
INFO_DIR = REPO_DIR / "infographics"
SOCIAL_DIR = REPO_DIR / "social"

NATIONAL_CHAIN_RE = re.compile(
    r"\b(singer|bradbury & co|stead & simpson|eastman'?s|maypole dairy|george oliver|w\.?\s*h\.?\s*smith|"
    r"marks and spencer|h\.?\s*samuel|trueform|cash & co|hepworth|montague burton|fifty shilling|john collier|"
    r"weaver to wearer|alexandre|great universal|universal stores|british home stores|hills and steele|hills & steele|"
    r"mac fisheries|national provincial|national westminster|natwest|lloyds bank|barclays|martins bank|midland bank|"
    r"united counties bank|county of glos|london and provincial bank|abbey national|halifax|cheltenham and gloucester|"
    r"provincial building|principality|general post office|newport post office|post office|western mail|bbc cymru|"
    r"salisbury'?s|salisburys|g\.?\s*a\.?\s*dunn|dunn & co|richard shops|willsons|c & a|paige|noel fashions|"
    r"watches of switzerland|ratners|meesons|max stone|rediffusion|boyds of bond|godfrey & co|spillers|tandy|"
    r"wimpy|mcdonald'?s|greggs|subway|william hill|betfred|tote offices|specsavers|toni & guy|supasnaps|"
    r"johnson cleaners|johnsons|bollom|anglian windows|dewhurst|ravel|greenlees|easiephit|van allan|wetherall|"
    r"manpower|staff uk|careers wales|meridian business|poundworld|pricerite|what!|tenovus|ty hafan|barnado|"
    r"help the aged|cancer research|yates'?s|chicago rock|reflex|edwards|hogarths|belvilla|ciro citterio|"
    r"french connection|hawkshead|foster bros|direct raincoat|stone-dri|famous army stores|national fur|"
    r"maynard'?s|bewlay|supercigs|supernews|slendos|fanbury|style & mantle|whitfields|jay'?s furnishing|"
    r"f\.?\s*jay & co|victoria tea co|bombay tea co|chinese tea|broomhall|peglers|waller bros|arthur cooper|"
    r"john dobell|fisons|pearl assurance|wesleyan|scottish equitable|s\.p\.c\.k|promoting christian|"
    r"south wales electricity|electricity dept|cadbury'?s|cardshops|card shop|civic electrical|atkinsons electrical)\b",
    re.I
)


def build_plate_7(rows, stats):
    w, h = 1400, 940
    svg = [svg_header(w, h, "The Two Sides of High Street & Chameleon Doorways")]
    svg.append(masthead_block(
        w, "PLATE VII · SPATIAL DIVIDE & MICRO-HISTORIES",
        "The Two Sides of High Street & Chameleon Doorways",
        "Comparing East vs. West sides from 1844 to 2026 (top) and profiling four landmark plots that reinvented themselves across generations (bottom)"
    ))

    years = list(range(1844, 2027))
    sectors = set(stats["sectors"])

    # Compute East vs West active & vacancy rate per year
    ew = {y: {"E_act": 0, "E_vac": 0, "W_act": 0, "W_vac": 0} for y in years}
    for r in rows:
        y = int(r["Year"])
        if y not in ew:
            continue
        side = "E" if r["Side"] == "East" else "W"
        sec = r["Macro_Sector_or_State"]
        if sec in sectors:
            ew[y][f"{side}_act"] += 1
        elif sec == "Vacant":
            ew[y][f"{side}_vac"] += 1

    # --- PANEL A (Top-Left): Active Plots East vs West ---
    ax0, ay0, aw, ah = 46, 148, 635, 320
    svg.append(f'<rect x="{ax0}" y="{ay0}" width="{aw}" height="{ah}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{ax0+18}" y="{ay0+26}" class="sec-head">A. Active Frontages: East Side vs. West Side</text>')
    svg.append(f'<text x="{ax0+18}" y="{ay0+44}" class="annot-sub">East (Nos.1–33) vs. West (Nat. Prov. Bank &amp; Nos.34–84), 1844–2026</text>')

    px0, px1 = ax0 + 44, ax0 + aw - 22
    py0, py1 = ay0 + 66, ay0 + ah - 36
    pw, ph = px1 - px0, py1 - py0

    def ax(y): return px0 + (y - 1844) / (2026 - 1844) * pw
    def ay(v): return py1 - (v / 62.0) * ph

    for v in (0, 20, 40, 60):
        yy = ay(v)
        svg.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1}" y2="{yy:.1f}" stroke="{PALETTE["grid"]}"/>')
        svg.append(f'<text x="{px0-8}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{v}</text>')

    e_act = rolling_avg([ew[y]["E_act"] for y in years], 1)
    w_act = rolling_avg([ew[y]["W_act"] for y in years], 1)
    e_act[0], e_act[-1] = ew[1844]["E_act"], ew[2026]["E_act"]
    w_act[0], w_act[-1] = ew[1844]["W_act"], ew[2026]["W_act"]

    svg.append(f'<polyline points="{" ".join(f"{ax(y):.1f},{ay(v):.1f}" for y, v in zip(years, w_act))}" fill="none" stroke="#274059" stroke-width="2.4"/>')
    svg.append(f'<polyline points="{" ".join(f"{ax(y):.1f},{ay(v):.1f}" for y, v in zip(years, e_act))}" fill="none" stroke="#7C1F16" stroke-width="2.4"/>')
    svg.append(f'<line x1="{px0}" y1="{py1}" x2="{px1}" y2="{py1}" stroke="{PALETTE["rule"]}" stroke-width="1.2"/>')

    for yr in (1850, 1880, 1910, 1940, 1972, 2000, 2026):
        svg.append(f'<text x="{ax(yr):.1f}" y="{py1+16}" text-anchor="middle" style="font-family:{FONT_MONO}; font-size:9.5px; fill:{PALETTE["ink_muted"]};">{yr}</text>')

    svg.append(f'<text x="{ax(1915):.1f}" y="{ay(55):.1f}" style="font-family:{FONT_SANS}; font-size:10.5px; font-weight:700; fill:#274059;">West Side (Peak 54 in 1906 · 24 in 2026)</text>')
    svg.append(f'<text x="{ax(1912):.1f}" y="{ay(26):.1f}" style="font-family:{FONT_SANS}; font-size:10.5px; font-weight:700; fill:#7C1F16;">East Side (Peak 40 in 1907 · 17 in 2026)</text>')

    # --- PANEL B (Top-Right): 2026 Vacancy Asymmetry & Decade Comparison ---
    bx0, by0_p, bw_p, bh_p = 708, 148, 646, 320
    svg.append(f'<rect x="{bx0}" y="{by0_p}" width="{bw_p}" height="{bh_p}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{bx0+18}" y="{by0_p+26}" class="sec-head">B. The 2026 Vacancy Divide: East vs. West</text>')
    svg.append(f'<text x="{bx0+18}" y="{by0_p+44}" class="annot-sub">Today the East side (Nos.1–33) carries double the commercial vacancy rate of the West side</text>')

    # Horizontal proportional bars for 2026 East vs West
    sides_26 = [
        ("East Side (Nos.1–33)", ew[2026]["E_act"], ew[2026]["E_vac"], "#7C1F16", by0_p + 84),
        ("West Side (NPB & Nos.34–84)", ew[2026]["W_act"], ew[2026]["W_vac"], "#274059", by0_p + 178),
    ]
    for slbl, sact, svac, scol, sy in sides_26:
        tot = sact + svac
        vac_pct = 100.0 * svac / tot if tot else 0
        bar_x, bar_w = bx0 + 24, bw_p - 48
        act_w = (sact / tot) * bar_w
        vac_w = (svac / tot) * bar_w
        svg.append(f'<text x="{bar_x}" y="{sy-10}" style="font-family:{FONT_SANS}; font-size:12.5px; font-weight:700; fill:{PALETTE["ink"]};">{esc(slbl)} — <tspan style="fill:#C43B2B;">{vac_pct:.1f}% Vacant</tspan> ({svac} of {tot} surviving plots)</text>')
        svg.append(f'<rect x="{bar_x}" y="{sy}" width="{act_w:.1f}" height="34" rx="2" fill="{scol}"/>')
        svg.append(f'<rect x="{bar_x+act_w:.1f}" y="{sy}" width="{vac_w:.1f}" height="34" rx="2" fill="#D94E3B"/>')
        svg.append(f'<text x="{bar_x+act_w/2:.1f}" y="{sy+21}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:11px; font-weight:700; fill:#FFF;">{sact} Active</text>')
        svg.append(f'<text x="{bar_x+act_w+vac_w/2:.1f}" y="{sy+21}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:11px; font-weight:700; fill:#FFF;">{svac} Vacant</text>')

    svg.append(f'<rect x="{bx0+24}" y="{by0_p+236}" width="{bw_p-48}" height="64" rx="3" fill="{PALETTE["paper"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="{bx0+38}" y="{by0_p+256}" class="annot-title" style="fill:{PALETTE["burgundy"]};">Why the Divide?</text>')
    svg.append(f'<text x="{bx0+38}" y="{by0_p+273}" class="annot-sub">East-side vacancies cluster in smaller plots (Nos.16–18, 20–21, 27–28), while West-side</text>')
    svg.append(f'<text x="{bx0+38}" y="{by0_p+288}" class="annot-sub">anchors (NatWest, McDonald’s, Careers Wales &amp; The Corn Exchange) hold larger footprints.</text>')

    # --- PANEL C (Bottom Full-Width): Four Chameleon Doorways ---
    cy0_p, ch_p = 486, 388
    svg.append(f'<rect x="46" y="{cy0_p}" width="{w-92}" height="{ch_p}" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
    svg.append(f'<text x="64" y="{cy0_p+28}" class="sec-head">C. Chameleon Doorways: How Single Plots Reinvented Themselves Across Eras</text>')
    svg.append(f'<text x="64" y="{cy0_p+47}" class="annot-sub">Tracking four landmark addresses from Victorian craft &amp; retail to twenty-first-century hospitality and services</text>')

    chameleons = [
        ("No.30 · Highest-Turnover Plot (28 Distinct Occupants)", [
            ("1844–62", "Cabinet Makers & Bee Hive Drapery", "#7C1F16"),
            ("1871–90", "SPCK & National Bank of Wales", "#274059"),
            ("1895–1929", "Cash & Co. Boot Manufacturers", "#7C1F16"),
            ("1930–97", "Hodges & Dunn & Co. Menswear", "#8F291E"),
            ("1998–2026", "Ciro Citterio → Ty Hafan → BR Stores", "#C89632"),
        ]),
        ("Nos.14–15 · From Coaching & Press HQ to Grassroots Music", [
            ("1821–58", "Masonic Hall & Auction Rooms", "#6E5073"),
            ("1859–96", "Keene's Newsagent & Confectioners", "#2E6B6E"),
            ("1897–1968", "South Wales Argus (72 Yrs HQ)", "#6E5073"),
            ("1971–2014", "Barclays → Andy's Bar → Rumours / Morgans", "#1B5742"),
            ("2017–2026", "Le Pub (Live Music Venue)", "#1B5742"),
        ]),
        ("Nos.22–25 · Market Entrance, Tailoring Palace & Craft Hub", [
            ("1844–1925", "Dew's Drapery, Burton / Crown & Dobell", "#7C1F16"),
            ("1929–75", "Montague Burton & BHS (Nos.25–26)", "#7C1F16"),
            ("1978–2014", "Wimpy → Newport Market / Vacant", "#DF8A3B"),
            ("2015–2024", "Urban Tap House / Tiny Rebel", "#1B5742"),
            ("2026", "Low and Slow BBQ (4 Plots)", "#DF8A3B"),
        ]),
        ("Nos.60–62 · A Century of Letters to Live Music", [
            ("1849–1978", "General Post Office (West Side Hub)", "#6E5073"),
            ("1980s–98", "Council Tax & Offices / Vacant", "#274059"),
            ("1999–2008", "Chicago Rock → Shout / Arabesque", "#1B5742"),
            ("2012–2024", "Offices / Vacant", "#D94E3B"),
            ("2025–2026", "The Corn Exchange (Live Music)", "#1B5742"),
        ]),
    ]

    for idx, (ctitle, eras) in enumerate(chameleons):
        cy = cy0_p + 68 + idx * 77
        svg.append(f'<text x="64" y="{cy}" style="font-family:{FONT_SERIF}; font-size:13.5px; font-weight:700; fill:{PALETTE["ink"]};">{esc(ctitle)}</text>')
        ew_box = (w - 128 - 4 * 8) / len(eras)
        for e_i, (eyrs, elbl, ecol) in enumerate(eras):
            ex = 64 + e_i * (ew_box + 8)
            ey = cy + 9
            svg.append(f'<rect x="{ex:.1f}" y="{ey}" width="{ew_box:.1f}" height="42" rx="3" fill="{ecol}" fill-opacity="0.92"/>')
            svg.append(f'<text x="{ex+10:.1f}" y="{ey+16}" style="font-family:{FONT_MONO}; font-size:9.8px; font-weight:700; fill:#FFF; opacity:0.9;">{esc(eyrs)}</text>')
            svg.append(f'<text x="{ex+10:.1f}" y="{ey+32}" style="font-family:{FONT_SANS}; font-size:10.5px; font-weight:700; fill:#FFF;">{esc(elbl)}</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive (1744–2026). East vs. West counts reflect ground-floor commercial frontages."))
    return "\n".join(svg)


def build_plate_8(rows, stats):
    w, h = 1400, 920
    svg = [svg_header(w, h, "Local Independents vs. National Chains (1844–2026)")]
    svg.append(masthead_block(
        w, "PLATE VIII · OWNERSHIP & CORPORATE WAVES",
        "Local Independents vs. National Chains (1844–2026)",
        "Share of active ground-floor frontages held by local independent businesses vs. national/regional chains and public bodies across 182 years"
    ))

    years = list(range(1844, 2027))
    sectors = set(stats["sectors"])
    by_yr = {y: {"nat": 0, "loc": 0} for y in years}
    for r in rows:
        y = int(r["Year"])
        if y not in by_yr or r["Macro_Sector_or_State"] not in sectors:
            continue
        if NATIONAL_CHAIN_RE.search(r["Primary_Occupant"]) or NATIONAL_CHAIN_RE.search(r["Full_Cell_Text"].split("|")[0]):
            by_yr[y]["nat"] += 1
        else:
            by_yr[y]["loc"] += 1

    loc_pct = [100.0 * by_yr[y]["loc"] / max(1, by_yr[y]["loc"] + by_yr[y]["nat"]) for y in years]
    sm_loc = rolling_avg(loc_pct, 1)
    sm_loc[0], sm_loc[-1] = loc_pct[0], loc_pct[-1]

    # --- PANEL A: 100% Stacked Area (Local bottom, National/Chain top) ---
    cx0, cx1 = 76, 1210
    cy0, cy1 = 166, 536
    cw, ch = cx1 - cx0, cy1 - cy0

    def x_of(yr): return cx0 + (yr - 1844) / (2026 - 1844) * cw
    def y_of(pct): return cy1 - (pct / 100.0) * ch

    svg.append(f'<text x="{cx0}" y="{cy0-14}" class="sec-head">A. The U-Shaped Ownership Arc: From Victorian Family Firms to Mid-Century Multiples and Back</text>')

    # Background = National/Chains (Slate Navy), Foreground polygon = Local Independents (Forest Emerald)
    svg.append(f'<rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="#274059" fill-opacity="0.9"/>')
    loc_pts = [f"{x_of(1844):.1f},{cy1:.1f}"] + [f"{x_of(y):.1f},{y_of(v):.1f}" for y, v in zip(years, sm_loc)] + [f"{x_of(2026):.1f},{cy1:.1f}"]
    svg.append(f'<polygon points="{" ".join(loc_pts)}" fill="#1B5742" fill-opacity="0.93" stroke="{PALETTE["paper"]}" stroke-width="1.2"/>')

    # 50% Parity dashed line
    y50 = y_of(50)
    svg.append(f'<line x1="{cx0}" y1="{y50:.1f}" x2="{cx1}" y2="{y50:.1f}" stroke="{PALETTE["paper"]}" stroke-dasharray="5,4" stroke-width="1.3" stroke-opacity="0.85"/>')
    for pct in (0, 25, 50, 75, 100):
        yy = y_of(pct)
        svg.append(f'<text x="{cx0-10}" y="{yy+4:.1f}" text-anchor="end" class="axis-lbl">{pct}%</text>')

    svg.append(f'<line x1="{cx0}" y1="{cy1}" x2="{cx1}" y2="{cy1}" stroke="{PALETTE["rule"]}" stroke-width="1.5"/>')
    for yr in range(1850, 2030, 10):
        if yr > 2026: continue
        xx = x_of(yr)
        svg.append(f'<line x1="{xx:.1f}" y1="{cy1}" x2="{xx:.1f}" y2="{cy1+6}" stroke="{PALETTE["rule"]}" stroke-width="1.2"/>')
        if yr != 2020:
            svg.append(f'<text x="{xx:.1f}" y="{cy1+21}" text-anchor="middle" class="axis-lbl">{yr}</text>')
    svg.append(f'<line x1="{x_of(2026):.1f}" y1="{cy1}" x2="{x_of(2026):.1f}" y2="{cy1+6}" stroke="{PALETTE["burgundy"]}" stroke-width="1.5"/>')
    svg.append(f'<text x="{x_of(2026):.1f}" y="{cy1+21}" text-anchor="middle" class="axis-lbl" style="font-weight:700; fill:{PALETTE["burgundy"]};">2026</text>')

    # In-area labels
    svg.append(f'<text x="{x_of(1888):.1f}" y="{y_of(40):.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:14px; font-weight:800; letter-spacing:1px; fill:#FFF;">LOCAL INDEPENDENT BUSINESSES</text>')
    svg.append(f'<text x="{x_of(1888):.1f}" y="{y_of(33):.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:11px; font-weight:600; fill:#E6F2EC;">100% in 1845 · Dipped to 35% in 1978 · Rebounded to 71% in 2026</text>')
    svg.append(f'<text x="{x_of(1962):.1f}" y="{y_of(80):.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:13.5px; font-weight:800; letter-spacing:1px; fill:#FFF;">NATIONAL CHAINS &amp; INSTITUTIONS</text>')
    svg.append(f'<text x="{x_of(1962):.1f}" y="{y_of(73):.1f}" text-anchor="middle" style="font-family:{FONT_SANS}; font-size:11px; font-weight:600; fill:#DCE6F0;">Crossed 53% in 1960 · Peaked at 65.2% (30 of 46 plots) in 1978</text>')

    # Key dots placed directly on actual trough (1977 on smoothed curve) and 2026 endpoint
    trough_yr = min(range(1940, 1990), key=lambda y: sm_loc[y - 1844])
    for myr, mlbl, dy in [(trough_yr, "1977–78 Chain Peak: 65.2%", 20), (2026, "2026: 70.7% Local", 28)]:
        mx, my = x_of(myr), y_of(sm_loc[myr - 1844])
        svg.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="5" fill="#F5EFE1" stroke="{PALETTE["burgundy"]}" stroke-width="2"/>')
        anch = "end" if myr == 2026 else "middle"
        svg.append(f'<text x="{mx - (10 if myr == 2026 else 0):.1f}" y="{my+dy:.1f}" text-anchor="{anch}" style="font-family:{FONT_SANS}; font-size:11px; font-weight:800; fill:#FFF;">{esc(mlbl)}</text>')

    # Right KPI column
    kx = 1228
    kpis = [
        ("100%", "Local in 1845", "57 of 57 shops", "#1B5742"),
        ("65.2%", "Chains in 1978", "30 of 46 frontages", "#274059"),
        ("70.7%", "Local in 2026", "29 of 41 frontages", "#1B5742"),
    ]
    for idx, (num, kh, ks, kcol) in enumerate(kpis):
        ky = cy0 + idx * 126
        svg.append(f'<rect x="{kx}" y="{ky}" width="126" height="112" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<rect x="{kx}" y="{ky}" width="5" height="112" rx="2" fill="{kcol}"/>')
        svg.append(f'<text x="{kx+16}" y="{ky+42}" style="font-family:{FONT_SERIF}; font-size:28px; font-weight:800; fill:{kcol};">{num}</text>')
        svg.append(f'<text x="{kx+16}" y="{ky+66}" style="font-family:{FONT_SANS}; font-size:11px; font-weight:700; fill:{PALETTE["ink"]};">{esc(kh)}</text>')
        svg.append(f'<text x="{kx+16}" y="{ky+84}" style="font-family:{FONT_SANS}; font-size:10px; fill:{PALETTE["ink_muted"]};">{esc(ks)}</text>')

    # --- PANEL B: Three Era Ownership Snapshots ---
    by0 = 584
    svg.append(f'<text x="46" y="{by0}" class="sec-head">B. Three Snapshots of High Street Ownership</text>')
    era_cards = [
        ("1860 · The Local Family Street", "98% Local Independents", "#1B5742", [
            "Almost every shopfront bore a Newport family name:",
            "• Nappers (Grocers) &amp; Henry Dew (Draper)",
            "• James Ewins (Confectioner) &amp; Edgar Fennell (Fish)",
            "• Mrs Morgan Evans (Books) &amp; Mrs Holmes (Millinery)",
            "• Thomas Jacob Jones &amp; E.J. Phillips (Chemists)",
            "Only one national/civic institution (General Post Office)."
        ]),
        ("1960 · Mid-Century National Multiples", "53% National Chains & Public Bodies (42 plots)", "#274059", [
            "Corporate multiples claimed over half the street:",
            "• Montague Burton, John Collier, Alexandre &amp; Dunn",
            "• British Home Stores, W.H. Smith &amp; Trueform Boots",
            "• Wimpy Bar, Mac Fisheries &amp; Watches of Switzerland",
            "• Nat. Provincial, Martins &amp; Lloyds Banks + GPO",
            "Local stalwarts (Masters, Cordy, Esdaile) held 47%."
        ]),
        ("2026 · The Independent Cultural Return", "71% Local Independents", "#7C1F16", [
            "As chain fashion left for retail parks, locals returned:",
            "• Le Pub, McCann’s, Carpenters &amp; The Corn Exchange",
            "• Low and Slow BBQ, Popadoms &amp; Arcadia Coffee",
            "• Riff Raff, Harrison Rabbitt, VJ Nails &amp; Optic Shop",
            "• BR Stores, Classic African Foods &amp; St David’s Hospice",
            "12 chain/public plots remain (NatWest, McDonald’s, Greggs)."
        ]),
    ]
    card_w = (w - 92 - 36) / 3
    for idx, (ctitle, cbadge, ccol, clines) in enumerate(era_cards):
        cx = 46 + idx * (card_w + 18)
        cy = by0 + 14
        svg.append(f'<rect x="{cx:.1f}" y="{cy}" width="{card_w:.1f}" height="248" rx="4" fill="{PALETTE["paper_card"]}" stroke="{PALETTE["rule_light"]}"/>')
        svg.append(f'<rect x="{cx:.1f}" y="{cy}" width="{card_w:.1f}" height="6" rx="2" fill="{ccol}"/>')
        svg.append(f'<text x="{cx+16:.1f}" y="{cy+30}" style="font-family:{FONT_SERIF}; font-size:15px; font-weight:800; fill:{PALETTE["ink"]};">{esc(ctitle)}</text>')
        svg.append(f'<text x="{cx+16:.1f}" y="{cy+50}" style="font-family:{FONT_MONO}; font-size:11px; font-weight:700; fill:{ccol};">{esc(cbadge)}</text>')
        svg.append(f'<line x1="{cx+16:.1f}" y1="{cy+60}" x2="{cx+card_w-16:.1f}" y2="{cy+60}" stroke="{PALETTE["rule_light"]}"/>')
        for l_i, line in enumerate(clines):
            svg.append(f'<text x="{cx+16:.1f}" y="{cy+84 + l_i*26}" style="font-family:{FONT_SANS}; font-size:11.2px; fill:{PALETTE["ink"] if l_i in (0,5) else PALETTE["ink_muted"]}; font-weight:{"700" if l_i == 0 else "400"};">{line}</text>')

    svg.append(footer_block(w, h, "Source: Newport High Street Master Archive (1844–2026). National/regional chains include UK multiples, clearing banks, GPO, utilities & national charities."))
    return "\n".join(svg)


def build_social_card(filename, kicker, big_num, headline, body_line, accent_col):
    w, h = 1200, 630
    svg = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        f'<rect width="{w}" height="{h}" fill="{PALETTE["paper"]}"/>',
        f'<rect x="18" y="18" width="{w-36}" height="{h-36}" fill="none" stroke="{PALETTE["rule"]}" stroke-width="2"/>',
        f'<rect x="24" y="24" width="{w-48}" height="{h-48}" fill="none" stroke="{PALETTE["rule_light"]}" stroke-width="1"/>',
        f'<rect x="56" y="56" width="10" height="{h-112}" rx="3" fill="{accent_col}"/>',
        f'<text x="92" y="92" style="font-family:{FONT_SANS}; font-size:18px; font-weight:800; letter-spacing:3px; fill:{PALETTE["burgundy"]};">NEWPORT CORNUCOPIA · HIGH STREET ARCHIVE</text>',
        f'<text x="92" y="128" style="font-family:{FONT_SANS}; font-size:16px; font-weight:700; letter-spacing:1.5px; fill:{PALETTE["brass"]};">{esc(kicker)}</text>',
        f'<text x="92" y="290" style="font-family:{FONT_SERIF}; font-size:128px; font-weight:900; fill:{accent_col};">{esc(big_num)}</text>',
        f'<text x="92" y="374" style="font-family:{FONT_SERIF}; font-size:40px; font-weight:800; fill:{PALETTE["ink"]};">{esc(headline)}</text>',
        f'<text x="92" y="432" style="font-family:{FONT_BODY}; font-size:23px; fill:{PALETTE["ink_muted"]};">{esc(body_line)}</text>',
        f'<line x1="92" y1="520" x2="{w-56}" y2="520" stroke="{PALETTE["rule_light"]}" stroke-width="1.5"/>',
        f'<text x="92" y="560" style="font-family:{FONT_SANS}; font-size:18px; font-weight:700; fill:{PALETTE["ink"]};">The Changing Soul of Newport High Street (1744–2026)</text>',
        f'<text x="{w-56}" y="560" text-anchor="end" style="font-family:{FONT_MONO}; font-size:17px; font-weight:700; fill:{PALETTE["burgundy"]};">hs.newportcornucopia.co.uk</text>',
        f'</svg>',
    ]
    svg_p = SOCIAL_DIR / f"{filename}.svg"
    png_p = SOCIAL_DIR / f"{filename}.png"
    svg_p.write_text("\n".join(svg), encoding="utf-8")
    render_svg_to_png(svg_p, png_p, w, h)
    svg_p.unlink(missing_ok=True)
    print(f"✔ Generated social card {png_p.name} ({w*2}×{h*2}px)")


def main():
    with open(ROWS_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(STATS_JSON, encoding="utf-8") as f:
        stats = json.load(f)

    INFO_DIR.mkdir(parents=True, exist_ok=True)
    SOCIAL_DIR.mkdir(parents=True, exist_ok=True)

    p7_svg = INFO_DIR / "07_two_sides_and_chameleons.svg"
    p7_png = INFO_DIR / "07_two_sides_and_chameleons.png"
    p7_svg.write_text(build_plate_7(rows, stats), encoding="utf-8")
    render_svg_to_png(p7_svg, p7_png, 1400, 940)
    print(f"✔ Generated {p7_svg.name} and {p7_png.name} (2800×1880px)")

    p8_svg = INFO_DIR / "08_independents_vs_chains.svg"
    p8_png = INFO_DIR / "08_independents_vs_chains.png"
    p8_svg.write_text(build_plate_8(rows, stats), encoding="utf-8")
    render_svg_to_png(p8_svg, p8_png, 1400, 920)
    print(f"✔ Generated {p8_svg.name} and {p8_png.name} (2800×1840px)")

    build_social_card(
        "card_01_clothes_extinction",
        "THE VANISHING CLOTHES SHOP",
        "41% → 0%",
        "From 33 clothing & shoe shops to zero",
        "Apparel ruled High Street in 1938. Since 2018, not a single clothes shop remains.",
        "#7C1F16",
    )
    build_social_card(
        "card_02_bulldozer_shrinkage",
        "THE 1972 OLD GREEN CLEARANCE",
        "32 Plots",
        "Nearly a third of High Street was demolished",
        "93 shops traded in 1906. Road widenings & Old Green erased 32 historic plots.",
        "#274059",
    )
    build_social_card(
        "card_03_hospitality_2026",
        "HIGH STREET IN 2026",
        "56.1%",
        "Pubs, live music & dining now lead the street",
        "Le Pub, The Corn Exchange, McCann's & cafes anchor 23 of 41 active frontages.",
        "#1B5742",
    )
    build_social_card(
        "card_04_independent_revival",
        "WHO OWNS HIGH STREET?",
        "70.7%",
        "Local independents have retaken High Street",
        "After chains peaked at 65% in 1978, local businesses now hold 29 of 41 active plots.",
        "#9A7432",
    )


if __name__ == "__main__":
    main()
