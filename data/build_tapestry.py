#!/usr/bin/env python3
"""
Builds Supplement I: The High Street Tapestry (tapestry.html) and its compact
data bundle (js/tapestry_data.js) — a full-viewport 114-door × 183-year
(20,862-tile) interactive space-time matrix of Newport High Street (1844–2026).
"""

import csv
import json
import re
from pathlib import Path
from generate_extras import NATIONAL_CHAIN_RE
from parse_and_analyze import DEMOLISHED_PLOTS

BASE_DIR = Path("/Users/robgale/Documents/Newport High Street Report")
ROWS_CSV = BASE_DIR / "data" / "classified_plot_years.csv"
STATS_JSON = BASE_DIR / "data" / "summary_stats.json"
JS_OUT = BASE_DIR / "js" / "tapestry_data.js"
HTML_OUT = BASE_DIR / "tapestry.html"

START_YR = 1844
END_YR = 2026
N_YEARS = END_YR - START_YR + 1  # 183 years

# Fixed 16-entry sector/state code table (0..9 active sectors, 10..15 states)
CODE_NAMES = [
    "Apparel, Drapery & Footwear",          # 0
    "Home, Hardware & Craft Makers",        # 1
    "Food, Grocery & Provisions",           # 2
    "Specialist Retail, Print & Luxury",    # 3
    "Finance, Legal & Professional",        # 4
    "Civic, Postal, Media & Utilities",     # 5
    "Health, Optical & Personal Care",      # 6
    "Charity, Discount & Betting",          # 7
    "Cafes, Dining & Fast Food",            # 8
    "Pubs, Inns, Hotels & Nightlife",       # 9
    "Vacant",                               # 10 (a)
    "Rebuilding",                           # 11 (b)
    "Market/Residential",                   # 12 (c)
    "Demolished",                           # 13 (d)
    "Unknown",                              # 14 (e)
    "Blank",                                # 15 (f)
]
NAME_TO_CODE = {name: i for i, name in enumerate(CODE_NAMES)}
HEX_DIGITS = "0123456789abcdef"


def clean_addr(addr: str) -> str:
    return re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", addr.strip())


def build_tapestry_data():
    with open(STATS_JSON, encoding="utf-8") as f:
        stats = json.load(f)

    # Ordered 114 numbered properties (exclude Prince's Chambers upstairs-only col if desired,
    # or include all columns from column_metadata so it matches Strip Map exactly)
    cols = []
    for c in stats["column_metadata"]:
        a = clean_addr(c["address"])
        if a == "Prince's Chambers":
            continue  # Upper-floor chambers only; keep Tapestry strictly ground-floor 114 doors
        short = (
            a.replace("No.", "")
            .replace("Nat. Provincial Bank", "NPB")
            .strip()
        )
        cols.append({
            "a": a,
            "short": short,
            "s": "E" if c["side"] == "East" else "W",
        })

    addr_to_idx = {c["a"]: i for i, c in enumerate(cols)}
    n_doors = len(cols)

    # Matrices: [door_idx][yr_offset]
    sec_grid = [[15] * N_YEARS for _ in range(n_doors)]
    flag_grid = [[0] * N_YEARS for _ in range(n_doors)]
    occ_by_door = [[] for _ in range(n_doors)]

    with open(ROWS_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            yr = int(r["Year"])
            if yr < START_YR or yr > END_YR:
                continue
            a = clean_addr(r["Address"])
            if a not in addr_to_idx:
                continue
            di = addr_to_idx[a]
            yi = yr - START_YR
            sec = r["Macro_Sector_or_State"]
            code = NAME_TO_CODE.get(sec, 15)
            sec_grid[di][yi] = code

            occ = r["Full_Cell_Text"].strip()
            p_occ = r["Primary_Occupant"].strip()
            flags = 0
            if code <= 9:
                if NATIONAL_CHAIN_RE.search(p_occ):
                    flags |= 1  # Bit 0: National Chain / Public Body
            if "?" in occ:
                flags |= 4  # Bit 2: Unconfirmed (?)
            flag_grid[di][yi] = flags

            if code != 15:
                occ_by_door[di].append((yr, occ.replace("\n", " · "), code))

    # Mark demolished plots on blank post-demolition years
    dem_clean = {clean_addr(k): v for k, v in DEMOLISHED_PLOTS.items()}
    for di, c in enumerate(cols):
        dem_info = dem_clean.get(c["a"])
        if not dem_info:
            continue
        dem_yr, dem_reason = dem_info
        for yi in range(N_YEARS):
            yr = START_YR + yi
            if yr >= dem_yr and sec_grid[di][yi] in (14, 15):
                sec_grid[di][yi] = 13
                occ_by_door[di].append((yr, f"Demolished ({dem_reason})", 13))

    # Run-length encode occupant blocks per door for fast hover & search
    blocks_by_door = []
    for di in range(n_doors):
        entries = occ_by_door[di]
        entries.sort(key=lambda x: x[0])
        blocks = []
        cur_occ, cur_code, s_yr, e_yr = None, None, None, None
        for yr, occ, code in entries:
            if occ == cur_occ and code == cur_code and yr == e_yr + 1:
                e_yr = yr
            else:
                if cur_occ is not None:
                    blocks.append([s_yr, e_yr, cur_occ, cur_code])
                cur_occ, cur_code, s_yr, e_yr = occ, code, yr, yr
        if cur_occ is not None:
            blocks.append([s_yr, e_yr, cur_occ, cur_code])
        blocks_by_door.append(blocks)

    sec_strings = ["".join(HEX_DIGITS[c] for c in row) for row in sec_grid]
    flag_strings = ["".join(HEX_DIGITS[f] for f in row) for row in flag_grid]

    # Quick counts for summary badges
    east_count = sum(1 for c in cols if c["s"] == "E")
    west_count = n_doors - east_count

    payload = {
        "startYear": START_YR,
        "endYear": END_YR,
        "codes": CODE_NAMES,
        "doors": cols,
        "eastCount": east_count,
        "westCount": west_count,
        "sec": sec_strings,
        "flg": flag_strings,
        "blocks": blocks_by_door,
    }

    JS_OUT.parent.mkdir(parents=True, exist_ok=True)
    js_text = "window.TAPESTRY_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    JS_OUT.write_text(js_text, encoding="utf-8")
    print(f"✔ Built {JS_OUT} ({len(js_text):,} bytes, {n_doors} doors × {N_YEARS} years = {n_doors * N_YEARS:,} tiles)")
    return n_doors, east_count, west_count


def build_tapestry_html(n_doors: int, east_count: int, west_count: int):
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>The High Street Tapestry (1844–2026) — Newport Cornucopia</title>
  <meta name="description" content="Explore all {n_doors} doorways × {N_YEARS} years ({n_doors * N_YEARS:,} door-years) of Newport High Street on one interactive space-time canvas.">
  <meta property="og:type" content="article">
  <meta property="og:url" content="https://hs.newportcornucopia.co.uk/tapestry.html">
  <meta property="og:title" content="The High Street Tapestry: 20,862 Door-Years of Newport High Street">
  <meta property="og:description" content="Every ground-floor doorway from No.1 to No.84 across 183 years (1844–2026) on one interactive broadsheet canvas.">
  <meta property="og:image" content="https://hs.newportcornucopia.co.uk/social/card_02_bulldozer_shrinkage.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700;900&family=JetBrains+Mono:wght@500;600;700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Playfair+Display:ital,wght@0,700;0,800;0,900;1,400&family=Plus+Jakarta+Sans:wght@400;600;700;800&family=UnifrakturMaguntia&display=swap" rel="stylesheet">
  <style>
    :root {{
      --paper: #f5efe1;
      --paper-dark: #eae0ca;
      --paper-card: #faf6ec;
      --ink: #1d1914;
      --ink-muted: #5a4e3f;
      --accent: #7c1f16;
      --accent-gold: #9a7432;
      --rule: #3a3126;
      --rule-light: rgba(58, 49, 38, 0.25);

      --font-masthead: 'UnifrakturMaguntia', 'Cinzel Decorative', Georgia, serif;
      --font-headline: 'Playfair Display', Georgia, serif;
      --font-body: 'Libre Baskerville', Georgia, serif;
      --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }}

    *, *::before, *::after {{ box-sizing: border-box; }}

    html {{
      background-color: #dfd4be;
      color: var(--ink);
    }}

    body {{
      margin: 0;
      padding: clamp(0.5rem, 1.8vw, 1.5rem);
      font-family: var(--font-body);
      line-height: 1.65;
    }}

    .broadsheet {{
      max-inline-size: 92rem;
      margin-inline: auto;
      background-color: var(--paper);
      border: 1px solid var(--rule);
      box-shadow: 0 18px 45px rgba(29, 25, 20, 0.18);
      padding: clamp(1rem, 2.5vw, 2.25rem);
      position: relative;
    }}

    .broadsheet::before {{
      content: "";
      position: absolute;
      inset: 0.45rem;
      border: 1px solid var(--rule-light);
      pointer-events: none;
    }}

    /* Edition Switcher Bar (Always Visible, Zero Hidden Menus) */
    .edition-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.6rem;
      background: var(--paper-dark);
      border: 1px solid var(--rule);
      padding: 0.45rem 0.75rem;
      margin-block-end: 1.25rem;
      font-family: var(--font-sans);
      font-size: 0.8rem;
    }}
    .edition-tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      align-items: center;
    }}
    .edition-label {{
      font-family: var(--font-mono);
      font-size: 0.7rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--ink-muted);
      margin-inline-end: 0.25rem;
    }}
    .edition-tab {{
      text-decoration: none;
      font-weight: 700;
      color: var(--ink);
      padding: 0.3rem 0.72rem;
      border-radius: 3px;
      border: 1px solid var(--rule-light);
      background: var(--paper-card);
    }}
    .edition-tab:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}
    .edition-tab.is-active {{
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }}

    /* Compact Masthead */
    .masthead {{
      text-align: center;
      border-block-end: 3px double var(--rule);
      padding-block-end: 1.1rem;
      margin-block-end: 1.25rem;
    }}
    .masthead-kicker {{
      font-family: var(--font-sans);
      font-size: 0.74rem;
      font-weight: 800;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: var(--accent);
      margin: 0 0 0.3rem;
    }}
    .headline {{
      font-family: var(--font-headline);
      font-size: clamp(1.65rem, 3.2vw, 2.5rem);
      font-weight: 900;
      line-height: 1.12;
      margin: 0 auto 0.45rem;
    }}
    .deck {{
      font-size: clamp(0.92rem, 1.15vw, 1.04rem);
      color: var(--ink-muted);
      max-inline-size: 56rem;
      margin: 0 auto;
      font-style: italic;
    }}

    /* Controls Toolbar */
    .controls-panel {{
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-radius: 4px;
      padding: 0.9rem 1rem;
      margin-block-end: 1rem;
      display: grid;
      gap: 0.75rem;
    }}
    .lens-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem;
    }}
    .ctrl-label {{
      font-family: var(--font-sans);
      font-size: 0.74rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ink-muted);
      margin-inline-end: 0.25rem;
    }}
    .lens-btn {{
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 700;
      background: var(--paper);
      color: var(--ink);
      border: 1px solid var(--rule-light);
      padding: 0.34rem 0.72rem;
      border-radius: 3px;
      cursor: pointer;
    }}
    .lens-btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}
    .lens-btn[aria-pressed="true"] {{
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }}
    .search-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.65rem;
    }}
    .search-wrap {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem;
      flex: 1 1 20rem;
    }}
    .tap-search {{
      font-family: var(--font-sans);
      font-size: 0.85rem;
      padding: 0.42rem 0.7rem;
      border: 1px solid var(--rule);
      border-radius: 3px;
      background: var(--paper);
      color: var(--ink);
      min-inline-size: 16rem;
      flex: 1 1 16rem;
      max-inline-size: 26rem;
    }}
    .try-chips {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.35rem;
      margin-block-start: 0.15rem;
      font-family: var(--font-sans);
      font-size: 0.74rem;
    }}
    .try-chip {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      font-weight: 600;
      background: var(--paper);
      color: var(--ink-muted);
      border: 1px dashed var(--rule-light);
      border-radius: 3px;
      padding: 0.16rem 0.5rem;
      cursor: pointer;
    }}
    .try-chip:hover {{
      border-style: solid;
      border-color: var(--accent);
      color: var(--accent);
      background: #fff;
    }}
    .search-count {{
      font-family: var(--font-mono);
      font-size: 0.75rem;
      color: var(--accent);
      font-weight: 700;
    }}
    .action-btn {{
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 700;
      background: var(--paper);
      color: var(--accent);
      border: 1px solid var(--accent);
      padding: 0.36rem 0.75rem;
      border-radius: 3px;
      cursor: pointer;
    }}
    .action-btn:hover {{
      background: var(--accent);
      color: #fff;
    }}

    /* Sticky Live Inspector */
    .inspector-bar {{
      position: sticky;
      top: 0;
      z-index: 15;
      background: rgba(250, 246, 236, 0.97);
      backdrop-filter: blur(4px);
      border: 1px solid var(--rule);
      border-inline-start: 5px solid var(--accent-gold);
      border-radius: 3px;
      padding: 0.65rem 0.95rem;
      margin-block-end: 0.85rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.65rem;
      min-block-size: 3.6rem;
      box-shadow: 0 6px 18px rgba(29, 25, 20, 0.08);
    }}
    .insp-main {{
      font-family: var(--font-sans);
      font-size: 0.88rem;
      flex: 1 1 24rem;
    }}
    .insp-meta {{
      font-family: var(--font-mono);
      font-size: 0.76rem;
      color: var(--ink-muted);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem;
    }}
    .pill {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 0.7rem;
      font-weight: 700;
      padding: 0.1rem 0.45rem;
      border-radius: 3px;
      border: 1px solid var(--rule-light);
      background: var(--paper-dark);
      color: var(--ink);
    }}
    .pill-chain {{ background: #dce6f0; color: #1b3652; border-color: #8aa5bf; }}
    .pill-local {{ background: #dceee4; color: #144734; border-color: #7eb09a; }}
    .pill-q {{ background: #efe3c6; color: #7c4a0d; border-color: #c9a763; }}

    /* Canvas Stage */
    .canvas-scroll {{
      overflow-x: auto;
      background: var(--paper-card);
      border: 1px solid var(--rule);
      border-radius: 4px;
      padding: 0.65rem;
    }}
    #tapestry-canvas {{
      display: block;
      margin-inline: auto;
      cursor: crosshair;
      touch-action: pan-y;
    }}

    /* Legend & Reading Guide */
    .legend-grid {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem 1rem;
      padding: 0.75rem 0.9rem;
      margin-block-start: 0.85rem;
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-radius: 4px;
      font-family: var(--font-sans);
      font-size: 0.77rem;
    }}
    .leg-item {{
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
    }}
    .leg-swatch {{
      inline-size: 0.85rem;
      block-size: 0.85rem;
      border-radius: 2px;
      border: 1px solid rgba(29,25,20,0.25);
      display: inline-block;
    }}

    .guide-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
      gap: 0.85rem;
      margin-block-start: 1.25rem;
    }}
    .guide-card {{
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-block-start: 3px solid var(--accent-gold);
      border-radius: 3px;
      padding: 0.75rem 0.9rem;
      font-family: var(--font-sans);
      font-size: 0.82rem;
    }}
    .guide-card strong {{
      display: block;
      font-family: var(--font-headline);
      font-size: 0.96rem;
      margin-block-end: 0.2rem;
      color: var(--ink);
    }}
  </style>
</head>
<body>
  <main class="broadsheet">
    <nav class="edition-bar" aria-label="Newport Cornucopia Special Edition">
      <div class="edition-tabs">
        <span class="edition-label">Special Edition:</span>
        <a class="edition-tab" href="./index.html">← Main Broadsheet Report</a>
        <a class="edition-tab is-active" href="./tapestry.html" aria-current="page">Supplement I · Tapestry</a>
        <a class="edition-tab" href="./flows.html">Supplement II · Trade Reincarnation</a>
        <a class="edition-tab" href="./walk.html">Supplement III · Street Walk</a>
      </div>
      <span style="font-family:var(--font-mono); font-size:0.72rem; color:var(--ink-muted);">{n_doors} Doors × {N_YEARS} Years · {n_doors * N_YEARS:,} Door-Years</span>
    </nav>

    <header class="masthead">
      <p class="masthead-kicker">Newport Cornucopia · Special Supplement I</p>
      <h1 class="headline">The High Street Tapestry (1844–2026)</h1>
      <p class="deck">Every ground-floor doorway from No.1 to No.84 plotted across 183 continuous years on a single interactive canvas. Hover any pixel to inspect a shop in time, switch lenses to reveal hidden patterns, or click any column to open that doorway’s full history.</p>
    </header>

    <section class="controls-panel" aria-label="Tapestry lenses and search">
      <div class="lens-row" id="lens-bar">
        <span class="ctrl-label">Lens:</span>
        <button type="button" class="lens-btn" data-lens="all" aria-pressed="true">All Trade Sectors</button>
        <button type="button" class="lens-btn" data-lens="apparel" aria-pressed="false">Apparel Rise &amp; Extinction</button>
        <button type="button" class="lens-btn" data-lens="hospitality" aria-pressed="false">Pubs, Music &amp; Dining</button>
        <button type="button" class="lens-btn" data-lens="ownership" aria-pressed="false">Local vs. National Chains</button>
        <button type="button" class="lens-btn" data-lens="vacancy" aria-pressed="false">Vacancy &amp; Clearances</button>
      </div>
      <div class="search-row">
        <div class="search-wrap">
          <span class="ctrl-label">Spotlight:</span>
          <input id="tap-search" class="tap-search" type="search" list="tapestry-suggestions" placeholder="Search a shop or trade…" aria-label="Spotlight business or trade on tapestry">
          <datalist id="tapestry-suggestions">
            <option value="Burton"></option>
            <option value="South Wales Argus"></option>
            <option value="W.H. Smith"></option>
            <option value="British Home Stores"></option>
            <option value="Post Office"></option>
            <option value="King's Head"></option>
            <option value="Murenger"></option>
            <option value="Greyhound"></option>
            <option value="Le Pub"></option>
            <option value="McDonald's"></option>
            <option value="Tailor"></option>
            <option value="Draper"></option>
            <option value="Bootmaker"></option>
            <option value="Butcher"></option>
            <option value="Chemist"></option>
            <option value="Grocer"></option>
            <option value="Confectioner"></option>
            <option value="Tobacconist"></option>
            <option value="Jeweller"></option>
            <option value="Optician"></option>
            <option value="Bank"></option>
            <option value="Saddler"></option>
            <option value="Ironmonger"></option>
            <option value="Photographer"></option>
            <option value="Hairdresser"></option>
            <option value="Records"></option>
            <option value="Cinema"></option>
            <option value="Cafe"></option>
          </datalist>
          <button type="button" id="clear-search" class="lens-btn" style="display:none;">Clear</button>
          <span id="search-count" class="search-count"></span>
        </div>
        <button type="button" id="download-png" class="action-btn">Download Poster PNG</button>
      </div>
      <div class="try-chips" id="try-chips" aria-label="Quick spotlight examples">
        <span class="ctrl-label" style="margin-inline-end:0.15rem;">Try:</span>
        <button type="button" class="try-chip" data-q="Burton">Burton</button>
        <button type="button" class="try-chip" data-q="Argus">Argus</button>
        <button type="button" class="try-chip" data-q="Butcher">Butcher</button>
        <button type="button" class="try-chip" data-q="Chemist">Chemist</button>
        <button type="button" class="try-chip" data-q="Boot">Bootmakers</button>
        <button type="button" class="try-chip" data-q="Tobacconist">Tobacconist</button>
        <button type="button" class="try-chip" data-q="Bank">Banks</button>
        <button type="button" class="try-chip" data-q="Photographer">Photographers</button>
        <button type="button" class="try-chip" data-q="Hairdress">Hairdressers</button>
      </div>
    </section>

    <div class="inspector-bar" id="inspector" aria-live="polite">
      <div class="insp-main" id="insp-main">
        <strong>Hover or tap anywhere on the Tapestry</strong> to inspect any of the {n_doors * N_YEARS:,} door-years. Click a tile to pin it and open its full 1744–2026 timeline.
      </div>
      <div class="insp-meta" id="insp-meta">
        <span>East Side: {east_count} doors (Nos.1–33)</span>
        <span>·</span>
        <span>West Side: {west_count} doors (NPB &amp; Nos.34–84)</span>
      </div>
    </div>

    <div class="canvas-scroll">
      <canvas id="tapestry-canvas" aria-label="Interactive space-time matrix of Newport High Street from 1844 to 2026"></canvas>
    </div>

    <div class="legend-grid" id="legend-bar" aria-label="Tapestry colour key"></div>

    <section class="guide-grid" aria-label="Patterns to spot in the tapestry">
      <div class="guide-card">
        <strong>1. Vertical Pillars of Permanence</strong>
        Unbroken vertical stripes mark High Street’s centurions — look for the deep navy column of <em>NatWest</em> (1865–2026) at the start of the West side and the emerald pillar of the <em>King’s Head</em> at <code>No.7-8</code>.
      </div>
      <div class="guide-card">
        <strong>2. The Interwar Crimson Wave</strong>
        Switch to <em>Apparel Rise &amp; Extinction</em> to watch deep crimson tailoring and footwear sweep across the middle bands in the 1920s–1960s, then vanish completely after 2017.
      </div>
      <div class="guide-card">
        <strong>3. The 1935 &amp; 1972 Bulldozer Cliffs</strong>
        Notice the sudden flat grey walls cutting cleanly across <code>Nos.71–77</code> in 1935 and <code>Nos.3–7</code>, <code>63–70</code>, and <code>78–84</code> in 1972 — the physical amputation of High Street for road widening and Old Green Roundabout.
      </div>
      <div class="guide-card">
        <strong>4. The Modern Emerald &amp; Amber Floor</strong>
        Along the bottom rows (2015–2026), hospitality greens and dining ambers expand across multi-plot blocks like <em>Le Pub</em>, <em>Low and Slow BBQ</em>, and <em>The Corn Exchange</em>.
      </div>
    </section>

    <footer style="border-block-start: 3px double var(--rule); margin-block-start: 1.5rem; padding-block-start: 1rem; display:flex; flex-wrap:wrap; justify-content:space-between; gap:1rem; font-family:var(--font-sans); font-size:0.8rem; color:var(--ink-muted);">
      <span><strong>Newport Cornucopia</strong> · Supplement I: The High Street Tapestry (1844–2026)</span>
      <a href="./index.html" style="color:var(--accent); font-weight:700; text-decoration:none;">← Return to Main Broadsheet Report</a>
    </footer>
  </main>

  <script src="./js/tapestry_data.js"></script>
  <script>
    const D = window.TAPESTRY_DATA;
    const N_DOORS = D.doors.length;
    const N_YEARS = D.endYear - D.startYear + 1;
    const EAST_N = D.eastCount;

    const CODE_COLORS = [
      "#7C1F16", // 0 Apparel
      "#A65A2A", // 1 Home/Hardware
      "#C89632", // 2 Food/Grocery
      "#2E6B6E", // 3 Specialist Retail
      "#274059", // 4 Finance/Legal
      "#6E5073", // 5 Civic/Postal/Media
      "#547D58", // 6 Health/Personal
      "#C86446", // 7 Charity/Discount/Betting
      "#DF8A3B", // 8 Cafes/Dining
      "#1B5742", // 9 Pubs/Inns/Music
      "#D94E3B", // 10 Vacant
      "#D1B375", // 11 Rebuilding
      "#7A8B99", // 12 Market/Residential
      "#CFC5B2", // 13 Demolished
      "#E6DEC9", // 14 Unknown
      "#EFE8D8"  // 15 Blank
    ];

    const MILESTONES = [
      {{ y: 1865, label: "1865 Nat. Prov. Bank" }},
      {{ y: 1893, label: "1893 Widening" }},
      {{ y: 1906, label: "1906 Peak (93 shops)" }},
      {{ y: 1935, label: "1935 Shaftesbury Rd" }},
      {{ y: 1938, label: "1938 Tailors Peak" }},
      {{ y: 1960, label: "1960 Chain Peak" }},
      {{ y: 1972, label: "1972 Old Green" }},
      {{ y: 2015, label: "2015 Friars Walk" }}
    ];

    // Layout geometry (logical CSS px)
    const PAD_L = 56;
    const PAD_R = 148;
    const PAD_T = 56;
    const PAD_B = 28;
    const CELL_W = 10;
    const CELL_H = 5;
    const ROAD_GAP = 22;

    const TOTAL_W = PAD_L + N_DOORS * CELL_W + ROAD_GAP + PAD_R;
    const TOTAL_H = PAD_T + N_YEARS * CELL_H + PAD_B;

    const canvas = document.getElementById('tapestry-canvas');
    const ctx = canvas.getContext('2d');
    const DPR = Math.min(window.devicePixelRatio || 1, 2);

    canvas.width = TOTAL_W * DPR;
    canvas.height = TOTAL_H * DPR;
    canvas.style.width = TOTAL_W + 'px';
    canvas.style.height = TOTAL_H + 'px';

    let currentLens = 'all';
    let searchQuery = '';
    let searchMask = null; // Uint8Array(N_DOORS * N_YEARS)
    let hoverCell = null;  // {{ di, yi }}
    let pinnedCell = null; // {{ di, yi }}

    function doorX(di) {{
      return PAD_L + di * CELL_W + (di >= EAST_N ? ROAD_GAP : 0);
    }}

    function yearY(yi) {{
      return PAD_T + yi * CELL_H;
    }}

    function hexVal(ch) {{
      const c = ch.charCodeAt(0);
      return c <= 57 ? c - 48 : c - 87;
    }}

    function lookupOccupant(di, yr) {{
      const blks = D.blocks[di];
      for (let i = 0; i < blks.length; i++) {{
        const b = blks[i];
        if (yr >= b[0] && yr <= b[1]) return b;
      }}
      return null;
    }}

    function computeSearchMask(q) {{
      const countEl = document.getElementById('search-count');
      const clearBtn = document.getElementById('clear-search');
      const trimmed = q.trim().toLowerCase();
      if (!trimmed) {{
        searchMask = null;
        countEl.textContent = '';
        clearBtn.style.display = 'none';
        return;
      }}
      clearBtn.style.display = 'inline-block';
      const mask = new Uint8Array(N_DOORS * N_YEARS);
      let hits = 0;
      let doorSet = new Set();
      for (let di = 0; di < N_DOORS; di++) {{
        const blks = D.blocks[di];
        for (let i = 0; i < blks.length; i++) {{
          const [sy, ey, occ, code] = blks[i];
          const secName = D.codes[code] || '';
          if (occ.toLowerCase().includes(trimmed) || secName.toLowerCase().includes(trimmed)) {{
            doorSet.add(di);
            for (let y = sy; y <= ey; y++) {{
              const yi = y - D.startYear;
              if (yi >= 0 && yi < N_YEARS) {{
                mask[di * N_YEARS + yi] = 1;
                hits++;
              }}
            }}
          }}
        }}
      }}
      searchMask = mask;
      countEl.textContent = hits > 0 ? `${{hits.toLocaleString()}} door-years across ${{doorSet.size}} doors` : 'No matches';
    }}

    function cellColor(code, flg, isMatch) {{
      if (searchMask) {{
        if (isMatch) return "#E5A823"; // Bright spotlight gold
        if (code === 13) return "#DDD5C4";
        if (code === 15) return "#F4EFE3";
        return "#E6DEC9";
      }}

      if (currentLens === 'all') {{
        return CODE_COLORS[code] || "#EFE8D8";
      }}
      if (currentLens === 'apparel') {{
        if (code === 0) return "#7C1F16";
        if (code === 13) return "#D4CBB8";
        return code <= 9 ? "#E5DCC8" : "#F3EDE0";
      }}
      if (currentLens === 'hospitality') {{
        if (code === 9) return "#1B5742";
        if (code === 8) return "#DF8A3B";
        if (code === 13) return "#D4CBB8";
        return code <= 9 ? "#E5DCC8" : "#F3EDE0";
      }}
      if (currentLens === 'ownership') {{
        if (code <= 9) return (flg & 1) ? "#274059" : "#1B5742";
        if (code === 13) return "#D4CBB8";
        return "#F3EDE0";
      }}
      if (currentLens === 'vacancy') {{
        if (code === 10) return "#D94E3B";
        if (code === 13) return "#6D6457";
        if (code === 11) return "#C89632";
        return code <= 9 ? "#E7DFCD" : "#F4EFE3";
      }}
      return CODE_COLORS[code];
    }}

    function renderLegend() {{
      const el = document.getElementById('legend-bar');
      let items = [];
      if (searchMask) {{
        items = [
          ["#E5A823", `Matching "${{searchQuery}}"`],
          ["#E6DEC9", "Other recorded shop"],
          ["#DDD5C4", "Demolished plot"]
        ];
      }} else if (currentLens === 'all') {{
        for (let i = 0; i <= 13; i++) items.push([CODE_COLORS[i], D.codes[i]]);
      }} else if (currentLens === 'apparel') {{
        items = [["#7C1F16", "Apparel, Drapery & Footwear"], ["#E5DCC8", "Other active trade"], ["#D4CBB8", "Demolished"]];
      }} else if (currentLens === 'hospitality') {{
        items = [["#1B5742", "Pubs, Inns, Hotels & Live Venues"], ["#DF8A3B", "Cafes, Dining & Fast Food"], ["#E5DCC8", "Other active trade"], ["#D4CBB8", "Demolished"]];
      }} else if (currentLens === 'ownership') {{
        items = [["#1B5742", "Local Independent Business"], ["#274059", "National / Regional Chain or Public Body"], ["#D4CBB8", "Demolished"]];
      }} else if (currentLens === 'vacancy') {{
        items = [["#D94E3B", "Vacant Shopfront"], ["#6D6457", "Permanently Demolished Plot"], ["#C89632", "Rebuilding"], ["#E7DFCD", "Active Shop"]];
      }}
      el.innerHTML = items.map(([col, lbl]) =>
        `<span class="leg-item"><span class="leg-swatch" style="background:${{col}};"></span>${{lbl}}</span>`
      ).join('');
    }}

    function drawTapestry() {{
      ctx.save();
      ctx.scale(DPR, DPR);

      // Parchment background
      ctx.fillStyle = "#FAF6EC";
      ctx.fillRect(0, 0, TOTAL_W, TOTAL_H);

      // Side headers
      ctx.fillStyle = "#1D1914";
      ctx.font = "800 12px 'Plus Jakarta Sans', sans-serif";
      ctx.textAlign = "left";
      ctx.fillText("EAST SIDE (Left Down from Bridge · Nos.1 → 33)", PAD_L, 20);
      ctx.fillText("WEST SIDE (Left Up from Bridge St · NPB & Nos.34 → 84)", doorX(EAST_N), 20);

      // Door number ticks along top
      ctx.fillStyle = "#5A4E3F";
      ctx.font = "700 8.5px 'JetBrains Mono', monospace";
      ctx.textAlign = "center";
      for (let di = 0; di < N_DOORS; di++) {{
        const d = D.doors[di];
        const isEdge = (di === 0 || di === EAST_N - 1 || di === EAST_N || di === N_DOORS - 1);
        const nearEdge = (di === 1 || di === EAST_N - 2 || di === EAST_N + 1 || di === N_DOORS - 2);
        if (isEdge || (!nearEdge && di % 4 === 0)) {{
          ctx.fillText(d.short, doorX(di) + CELL_W / 2, PAD_T - 8);
        }}
      }}

      // Roadway strip between East & West
      const roadX = PAD_L + EAST_N * CELL_W + 3;
      ctx.fillStyle = "#EAE0CA";
      ctx.fillRect(roadX, PAD_T, ROAD_GAP - 6, N_YEARS * CELL_H);
      ctx.save();
      ctx.translate(roadX + (ROAD_GAP - 6) / 2 + 3, PAD_T + (N_YEARS * CELL_H) / 2);
      ctx.rotate(-Math.PI / 2);
      ctx.fillStyle = "#8C7D6B";
      ctx.font = "700 9px 'Plus Jakarta Sans', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("WESTGATE SQUARE", 0, 0);
      ctx.restore();

      // Draw all 20,862 cells
      for (let di = 0; di < N_DOORS; di++) {{
        const x = doorX(di);
        const sStr = D.sec[di];
        const fStr = D.flg[di];
        for (let yi = 0; yi < N_YEARS; yi++) {{
          const code = hexVal(sStr[yi]);
          const flg = hexVal(fStr[yi]);
          const isMatch = searchMask ? searchMask[di * N_YEARS + yi] === 1 : false;
          ctx.fillStyle = cellColor(code, flg, isMatch);
          ctx.fillRect(x, PAD_T + yi * CELL_H, CELL_W - 0.8, CELL_H - 0.5);
        }}
      }}

      // Decade Y-axis ticks on left
      ctx.textAlign = "right";
      ctx.font = "700 10px 'JetBrains Mono', monospace";
      for (let yr = 1850; yr <= 2026; yr += 10) {{
        const yi = yr - D.startYear;
        const y = yearY(yi) + 3.5;
        ctx.fillStyle = "#5A4E3F";
        ctx.fillText(String(yr), PAD_L - 8, y);
        ctx.strokeStyle = "rgba(29,25,20,0.12)";
        ctx.lineWidth = 0.7;
        ctx.beginPath();
        ctx.moveTo(PAD_L, yearY(yi));
        ctx.lineTo(PAD_L + N_DOORS * CELL_W + ROAD_GAP, yearY(yi));
        ctx.stroke();
      }}
      ctx.fillStyle = "#7C1F16";
      ctx.fillText("2026", PAD_L - 8, yearY(N_YEARS - 1) + 4);

      // Right-hand milestone callouts
      const rightEdge = PAD_L + N_DOORS * CELL_W + ROAD_GAP;
      ctx.textAlign = "left";
      ctx.font = "700 9.5px 'Plus Jakarta Sans', sans-serif";
      MILESTONES.forEach(m => {{
        const yi = m.y - D.startYear;
        const y = yearY(yi) + CELL_H / 2;
        ctx.strokeStyle = "rgba(124,31,22,0.45)";
        ctx.setLineDash([3, 3]);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(PAD_L, y);
        ctx.lineTo(rightEdge + 6, y);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = "#7C1F16";
        ctx.fillText(m.label, rightEdge + 10, y + 3);
      }});

      // Crosshair for hover or pinned cell
      const active = hoverCell || pinnedCell;
      if (active) {{
        const hx = doorX(active.di);
        const hy = yearY(active.yi);
        ctx.strokeStyle = "rgba(29, 25, 20, 0.75)";
        ctx.lineWidth = 1.2;
        ctx.strokeRect(hx - 0.5, PAD_T, CELL_W + 0.2, N_YEARS * CELL_H);
        ctx.strokeRect(PAD_L, hy - 0.5, N_DOORS * CELL_W + ROAD_GAP, CELL_H + 0.5);
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 2;
        ctx.strokeRect(hx - 1, hy - 1, CELL_W + 1, CELL_H + 1);
      }}

      ctx.restore();
    }}

    function updateInspector(cell, isPinned) {{
      const mainEl = document.getElementById('insp-main');
      const metaEl = document.getElementById('insp-meta');
      if (!cell) return;
      const d = D.doors[cell.di];
      const yr = D.startYear + cell.yi;
      const code = hexVal(D.sec[cell.di][cell.yi]);
      const flg = hexVal(D.flg[cell.di][cell.yi]);
      const secName = D.codes[code];
      const blk = lookupOccupant(cell.di, yr);
      const occText = blk ? blk[2] : (code === 13 ? "Demolished plot" : "Unrecorded");
      const spanText = blk ? (blk[0] === blk[1] ? `${{blk[0]}}` : `${{blk[0]}}–${{blk[1]}}`) : `${{yr}}`;
      const swatch = `<span style="display:inline-block;width:11px;height:11px;border-radius:2px;background:${{CODE_COLORS[code]}};margin-right:6px;vertical-align:middle;"></span>`;
      const badges = [];
      if (code <= 9) {{
        badges.push((flg & 1) ? '<span class="pill pill-chain">National Chain / Public</span>' : '<span class="pill pill-local">Local Independent</span>');
      }}
      if (flg & 4) badges.push('<span class="pill pill-q">Unconfirmed ?</span>');

      mainEl.innerHTML = `${{swatch}}<strong>${{d.a}} (${{d.s === 'E' ? 'East' : 'West'}} Side) · ${{yr}}</strong> — ${{occText}} <span style="color:var(--ink-muted); font-size:0.8rem;">(span: ${{spanText}})</span> ${{badges.join(' ')}}`;
      metaEl.innerHTML = `<span class="pill">${{secName}}</span> <a href="./index.html#door=${{encodeURIComponent(d.a)}}" style="color:var(--accent); font-weight:700; text-decoration:none;">Full history for ${{d.a}} →</a>${{isPinned ? ' <button type="button" id="unpin-btn" class="lens-btn" style="padding:0.12rem 0.45rem;font-size:0.7rem;">Unpin</button>' : ''}}`;
      const unpin = document.getElementById('unpin-btn');
      if (unpin) unpin.addEventListener('click', () => {{ pinnedCell = null; drawTapestry(); }});
    }}

    function hitTest(evt) {{
      const rect = canvas.getBoundingClientRect();
      const x = (evt.clientX - rect.left) * (TOTAL_W / rect.width);
      const y = (evt.clientY - rect.top) * (TOTAL_H / rect.height);
      const yi = Math.floor((y - PAD_T) / CELL_H);
      if (yi < 0 || yi >= N_YEARS) return null;

      let di = -1;
      if (x >= PAD_L && x < PAD_L + EAST_N * CELL_W) {{
        di = Math.floor((x - PAD_L) / CELL_W);
      }} else if (x >= doorX(EAST_N) && x < doorX(EAST_N) + (N_DOORS - EAST_N) * CELL_W) {{
        di = EAST_N + Math.floor((x - doorX(EAST_N)) / CELL_W);
      }}
      if (di < 0 || di >= N_DOORS) return null;
      return {{ di, yi }};
    }}

    canvas.addEventListener('mousemove', e => {{
      const hit = hitTest(e);
      if (!hit) {{
        if (hoverCell) {{
          hoverCell = null;
          drawTapestry();
          if (pinnedCell) updateInspector(pinnedCell, true);
        }}
        return;
      }}
      if (!hoverCell || hoverCell.di !== hit.di || hoverCell.yi !== hit.yi) {{
        hoverCell = hit;
        drawTapestry();
        updateInspector(hit, false);
      }}
    }});

    canvas.addEventListener('mouseleave', () => {{
      hoverCell = null;
      drawTapestry();
      if (pinnedCell) updateInspector(pinnedCell, true);
    }});

    canvas.addEventListener('click', e => {{
      const hit = hitTest(e);
      if (!hit) return;
      pinnedCell = hit;
      drawTapestry();
      updateInspector(hit, true);
    }});

    // Lens buttons
    document.querySelectorAll('#lens-bar .lens-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        currentLens = btn.dataset.lens;
        document.querySelectorAll('#lens-bar .lens-btn').forEach(b =>
          b.setAttribute('aria-pressed', b === btn ? 'true' : 'false')
        );
        renderLegend();
        drawTapestry();
      }});
    }});

    // Search spotlight
    const searchInput = document.getElementById('tap-search');
    const clearBtn = document.getElementById('clear-search');
    searchInput.addEventListener('input', () => {{
      searchQuery = searchInput.value;
      computeSearchMask(searchQuery);
      renderLegend();
      drawTapestry();
    }});
    clearBtn.addEventListener('click', () => {{
      searchInput.value = '';
      searchQuery = '';
      computeSearchMask('');
      renderLegend();
      drawTapestry();
    }});
    document.querySelectorAll('#try-chips .try-chip').forEach(chip => {{
      chip.addEventListener('click', () => {{
        searchInput.value = chip.dataset.q;
        searchQuery = chip.dataset.q;
        computeSearchMask(searchQuery);
        renderLegend();
        drawTapestry();
      }});
    }});

    // Download PNG
    document.getElementById('download-png').addEventListener('click', () => {{
      hoverCell = null;
      pinnedCell = null;
      drawTapestry();
      const a = document.createElement('a');
      a.download = `newport-high-street-tapestry-${{currentLens}}.png`;
      a.href = canvas.toDataURL('image/png');
      a.click();
    }});

    renderLegend();
    drawTapestry();
  </script>
</body>
</html>
"""
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"✔ Built {HTML_OUT} ({len(html):,} bytes)")


def main():
    n_doors, east_count, west_count = build_tapestry_data()
    build_tapestry_html(n_doors, east_count, west_count)


if __name__ == "__main__":
    main()
