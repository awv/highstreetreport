#!/usr/bin/env python3
"""
Builds Supplement III: Walk Down High Street (walk.html) — an interactive,
stylised architectural shopfront elevation of East & West sides (1844–2026)
with multi-plot facade merging, era-aware awnings/signboards, landmark lanes,
and ghostly 1894/1935/1972 demolition outlines.

Reuses js/tapestry_data.js directly (zero extra data bundle!).
"""

import json
import re
from pathlib import Path
from parse_and_analyze import LANDMARKS_AFTER

BASE_DIR = Path("/Users/robgale/Documents/Newport High Street Report")
HTML_OUT = BASE_DIR / "walk.html"


def clean_addr(addr: str) -> str:
    return re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", addr.strip())


def build_walk_html():
    landmarks_clean = {
        clean_addr(k): v
        for k, v in LANDMARKS_AFTER.items()
        if not v.startswith("End of")
    }
    landmarks_json = json.dumps(landmarks_clean, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Walk Down High Street (1844–2026) — Newport Cornucopia</title>
  <meta name="description" content="Stroll an interactive architectural elevation of Newport High Street from 1844 to 2026. Watch shopfronts merge, awnings shift, and the 1972 clearance reshape the street.">
  <meta property="og:type" content="article">
  <meta property="og:url" content="https://hs.newportcornucopia.co.uk/walk.html">
  <meta property="og:title" content="Walk Down Newport High Street (1844–2026)">
  <meta property="og:description" content="Drag the Time Dial to stroll past every numbered shopfront on East & West sides across 183 years.">
  <meta property="og:image" content="https://hs.newportcornucopia.co.uk/social/card_03_hospitality_2026.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700;900&family=JetBrains+Mono:wght@500;600;700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Playfair+Display:ital,wght@0,700;0,800;0,900;1,400&family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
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

      --font-headline: 'Playfair Display', Georgia, serif;
      --font-body: 'Libre Baskerville', Georgia, serif;
      --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }}

    *, *::before, *::after {{ box-sizing: border-box; }}
    html {{ background-color: #dfd4be; color: var(--ink); }}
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

    /* Edition Switcher Bar */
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
    .edition-tabs {{ display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; }}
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
    .edition-tab:hover {{ border-color: var(--accent); color: var(--accent); }}
    .edition-tab.is-active {{ background: var(--accent); color: #fff; border-color: var(--accent); }}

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

    /* Sticky Time Dial */
    .time-dock {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(250, 246, 236, 0.97);
      backdrop-filter: blur(4px);
      border: 1px solid var(--rule);
      border-radius: 4px;
      padding: 0.85rem 1.05rem;
      margin-block-end: 1.15rem;
      box-shadow: 0 8px 20px rgba(29, 25, 20, 0.1);
    }}
    .dock-top {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      margin-block-end: 0.5rem;
    }}
    .yr-big {{
      font-family: var(--font-headline);
      font-size: 2.2rem;
      font-weight: 900;
      color: var(--accent);
      line-height: 1;
    }}
    .era-tag {{
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 700;
      background: var(--paper-dark);
      padding: 0.25rem 0.65rem;
      border-radius: 3px;
      border: 1px solid var(--rule-light);
    }}
    .dock-stats {{
      font-family: var(--font-mono);
      font-size: 0.76rem;
      color: var(--ink-muted);
    }}
    input[type="range"].dial-slider {{
      inline-size: 100%;
      accent-color: var(--accent);
      cursor: pointer;
      height: 1.6rem;
    }}
    .dock-pills {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem;
      margin-block-start: 0.35rem;
    }}
    .pill-group {{ display: flex; flex-wrap: wrap; gap: 0.35rem; align-items: center; }}
    .pill-btn {{
      font-family: var(--font-mono);
      font-size: 0.73rem;
      font-weight: 700;
      background: var(--paper);
      color: var(--ink);
      border: 1px solid var(--rule-light);
      padding: 0.25rem 0.58rem;
      border-radius: 3px;
      cursor: pointer;
    }}
    .pill-btn:hover {{ border-color: var(--accent); color: var(--accent); }}
    .pill-btn[aria-pressed="true"] {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
    .play-btn {{
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 800;
      background: var(--paper-card);
      color: var(--accent);
      border: 1px solid var(--accent);
      padding: 0.28rem 0.72rem;
      border-radius: 3px;
      cursor: pointer;
    }}
    .play-btn:hover, .play-btn[aria-pressed="true"] {{ background: var(--accent); color: #fff; }}
    .yr-jump-group {{
      display: inline-flex;
      align-items: stretch;
      border: 1.5px solid var(--accent);
      border-radius: 3px;
      overflow: hidden;
      background: var(--paper);
    }}
    .yr-jump-input {{
      font-family: var(--font-mono);
      font-size: 0.82rem;
      font-weight: 700;
      width: 4.5rem;
      padding: 0.22rem 0.35rem;
      border: 0;
      background: var(--paper);
      color: var(--ink);
      text-align: center;
    }}
    .yr-jump-input:focus {{ outline: none; background: #fff; }}
    .yr-jump-btn {{
      font-family: var(--font-sans);
      font-size: 0.75rem;
      font-weight: 800;
      background: var(--accent);
      color: #fff;
      border: 0;
      padding: 0.24rem 0.65rem;
      cursor: pointer;
    }}
    .yr-jump-btn:hover {{ background: #5b150e; }}

    /* Selected Shop Detail Strip */
    .shop-detail {{
      margin-block-start: 0.65rem;
      padding-block-start: 0.55rem;
      border-block-start: 1px solid var(--rule-light);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      font-family: var(--font-sans);
      font-size: 0.84rem;
    }}

    /* Architectural Street Elevation */
    .side-section {{
      margin-block-end: 1.65rem;
    }}
    .side-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 0.5rem;
      margin-block-end: 0.5rem;
      font-family: var(--font-sans);
    }}
    .side-header h2 {{
      font-family: var(--font-headline);
      font-size: 1.25rem;
      margin: 0;
    }}
    .side-dir {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 700;
      color: var(--accent-gold);
    }}

    .street-scroll {{
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      touch-action: pan-x pan-y;
      background: linear-gradient(180deg, #e7dfd0 0%, #f3ede0 68%, #c9bea8 68%, #b9ad95 100%);
      border: 1px solid var(--rule);
      border-radius: 4px;
      padding: 1.4rem 1rem 0.9rem;
    }}
    @media (max-width: 860px) {{
      .time-dock {{
        position: static;
        box-shadow: none;
      }}
      .walk-legend {{
        flex-wrap: nowrap;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        padding-bottom: 0.35rem;
      }}
      .wleg-btn {{
        flex: none;
        white-space: nowrap;
      }}
    }}
    .facade-row {{
      display: inline-flex;
      align-items: flex-end;
      gap: 3px;
      min-inline-size: max-content;
      padding-block-end: 0.45rem;
      border-block-end: 6px solid #7d7262;
    }}

    /* Individual / Merged Shopfront Building */
    .shop-bldg {{
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      background: #faf6ec;
      border: 1px solid #3a3126;
      border-bottom: 0;
      border-radius: 3px 3px 0 0;
      cursor: pointer;
      position: relative;
      transition: transform 0.12s ease, box-shadow 0.12s ease;
      text-align: left;
      padding: 0;
      color: var(--ink);
    }}
    .shop-bldg:hover, .shop-bldg:focus-visible {{
      transform: translateY(-4px);
      box-shadow: 0 8px 18px rgba(29, 25, 20, 0.22);
      z-index: 5;
      outline: 2px solid var(--accent);
    }}
    .bldg-roof {{
      height: 10px;
      border-bottom: 2px solid rgba(29, 25, 20, 0.25);
      background: repeating-linear-gradient(90deg, rgba(29,25,20,0.08), rgba(29,25,20,0.08) 6px, transparent 6px, transparent 12px);
    }}
    .bldg-upper {{
      padding: 6px 6px 5px;
      display: flex;
      justify-content: space-around;
      gap: 4px;
      background: #efe7d6;
      border-bottom: 1px solid rgba(29, 25, 20, 0.18);
    }}
    .upper-win {{
      width: 14px;
      height: 20px;
      background: #d8e0e4;
      border: 1px solid #6b5e4f;
      border-radius: 2px 2px 0 0;
      box-shadow: inset 0 0 0 1px rgba(255,255,255,0.45);
    }}
    .bldg-fascia {{
      padding: 5px 4px;
      color: #fff;
      font-family: var(--font-sans);
      font-size: 0.62rem;
      font-weight: 800;
      line-height: 1.18;
      letter-spacing: 0.01em;
      text-align: center;
      min-block-size: 2.4rem;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow-wrap: break-word;
      hyphens: auto;
      border-block: 1px solid rgba(0, 0, 0, 0.22);
    }}
    .bldg-awning {{
      height: 7px;
      background: repeating-linear-gradient(90deg, rgba(255,255,255,0.42), rgba(255,255,255,0.42) 6px, transparent 6px, transparent 12px);
      border-bottom: 1px solid rgba(29, 25, 20, 0.25);
    }}
    .bldg-ground {{
      height: 44px;
      padding: 4px 5px 0;
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 4px;
      background: #f5efe1;
    }}
    .shop-win {{
      flex: 1;
      height: 32px;
      background: linear-gradient(135deg, #f8f0d8 0%, #e5d8b8 100%);
      border: 1.5px solid #4a3f33;
      border-radius: 1px;
      margin-bottom: 5px;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 2px 3px;
      font-family: var(--font-sans);
      font-size: 0.53rem;
      font-weight: 700;
      line-height: 1.08;
      color: #3a3126;
      letter-spacing: 0;
      overflow: hidden;
    }}
    .shop-bldg.is-dimmed {{
      opacity: 0.24;
    }}
    .walk-legend {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.35rem 0.65rem;
      margin-block-start: 0.6rem;
      padding-block-start: 0.5rem;
      border-block-start: 1px solid var(--rule-light);
      font-family: var(--font-sans);
      font-size: 0.72rem;
    }}
    .wleg-btn {{
      display: inline-flex;
      align-items: center;
      gap: 0.3rem;
      background: transparent;
      border: 1px solid transparent;
      border-radius: 3px;
      padding: 0.14rem 0.42rem;
      cursor: pointer;
      font-family: inherit;
      font-size: inherit;
      font-weight: 600;
      color: var(--ink);
    }}
    .wleg-btn:hover {{
      background: var(--paper);
      border-color: var(--rule-light);
    }}
    .wleg-btn[aria-pressed="true"] {{
      background: var(--ink);
      color: #fff;
    }}
    .wleg-swatch {{
      width: 10px;
      height: 10px;
      border-radius: 2px;
      display: inline-block;
      border: 1px solid rgba(0,0,0,0.2);
    }}
    .shop-door {{
      width: 14px;
      height: 36px;
      background: #5a3825;
      border: 1px solid #2b1a11;
      border-bottom: 0;
      border-radius: 2px 2px 0 0;
      flex: none;
    }}
    .bldg-num {{
      font-family: var(--font-mono);
      font-size: 0.64rem;
      font-weight: 700;
      text-align: center;
      padding: 2px 3px;
      background: #2b241c;
      color: #f5efe1;
      letter-spacing: 0.02em;
    }}

    /* Vacant shopfront styling */
    .shop-bldg.is-vacant .shop-win {{
      background: repeating-linear-gradient(45deg, #c9bfb0, #c9bfb0 5px, #b5aa99 5px, #b5aa99 10px);
    }}
    .shop-bldg.is-vacant .bldg-fascia {{
      background: #c84b39 !important;
    }}

    /* Demolished / Cleared Road-Scheme Zone (grouped contiguous block) */
    .cleared-zone {{
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      min-inline-size: 132px;
      padding: 0.65rem 0.85rem;
      height: 86px;
      background: repeating-linear-gradient(-45deg, rgba(168, 157, 138, 0.22), rgba(168, 157, 138, 0.22) 6px, rgba(245, 239, 225, 0.45) 6px, rgba(245, 239, 225, 0.45) 12px);
      border: 1.5px dashed #8a7f6f;
      border-bottom: 0;
      border-radius: 3px 3px 0 0;
      color: #5a4e3f;
      cursor: pointer;
      text-align: center;
      font-family: var(--font-sans);
    }}
    .cleared-zone:hover, .cleared-zone:focus-visible {{
      border-color: var(--accent);
      background-color: rgba(124, 31, 22, 0.06);
      outline: 2px solid var(--accent);
    }}
    .cleared-badge {{
      font-family: var(--font-mono);
      font-size: 0.64rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--accent);
      margin-block-end: 0.2rem;
    }}
    .cleared-nos {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--ink);
    }}
    .cleared-why {{
      font-size: 0.66rem;
      color: var(--ink-muted);
      margin-block-start: 0.15rem;
    }}

    /* Intersecting Lane / Arcade Marker */
    .lane-gap {{
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: flex-end;
      width: 24px;
      height: 142px;
      margin-inline: 3px;
      border-inline: 1px dashed rgba(124, 31, 22, 0.45);
      background: rgba(124, 31, 22, 0.05);
      padding-bottom: 6px;
    }}
    .lane-text {{
      writing-mode: vertical-rl;
      transform: rotate(180deg);
      font-family: var(--font-sans);
      font-size: 0.64rem;
      font-weight: 800;
      color: var(--accent);
      letter-spacing: 0.04em;
      white-space: nowrap;
    }}
  </style>
</head>
<body>
  <main class="broadsheet">
    <nav class="edition-bar" aria-label="Newport Cornucopia Special Edition">
      <div class="edition-tabs">
        <span class="edition-label">Special Edition:</span>
        <a class="edition-tab" href="./index.html">← Main Broadsheet Report</a>
        <a class="edition-tab" href="./tapestry.html">Supplement I · Tapestry</a>
        <a class="edition-tab" href="./flows.html">Supplement II · Trade Reincarnation</a>
        <a class="edition-tab is-active" href="./walk.html" aria-current="page">Supplement III · Street Walk</a>
      </div>
      <span style="font-family:var(--font-mono); font-size:0.72rem; color:var(--ink-muted);">Stylised Shopfront Elevation · 1844–2026</span>
    </nav>

    <header class="masthead">
      <p class="masthead-kicker">Newport Cornucopia · Special Supplement III</p>
      <h1 class="headline">Walk Down Newport High Street (1844–2026)</h1>
      <p class="deck">Drag the Time Dial to stroll past both sides of High Street in any year. Neighbouring plots occupied by the same firm merge into wide multi-bay frontages, side arcades mark your route, and cleared blocks fade into ghost outlines.</p>
    </header>

    <section class="time-dock" aria-label="Time Dial Controls">
      <div class="dock-top">
        <div style="display:flex; flex-wrap:wrap; align-items:center; gap:0.65rem;">
          <span id="yr-big" class="yr-big">1938</span>
          <span id="era-tag" class="era-tag">Interwar Chain Tailors Peak</span>
          <button id="play-walk" type="button" class="play-btn" aria-pressed="false">▶ Play 1850–2026</button>
          <div class="yr-jump-group" title="Jump directly to any year between 1844 and 2026">
            <input id="walk-year-input" class="yr-jump-input" type="number" min="1844" max="2026" value="1938" aria-label="Enter a year between 1844 and 2026">
            <button id="walk-year-go" type="button" class="yr-jump-btn">Go</button>
          </div>
        </div>
        <div id="dock-stats" class="dock-stats"></div>
      </div>
      <input id="dial-slider" class="dial-slider" type="range" min="1844" max="2026" value="1938" aria-label="Select year from 1844 to 2026">
      <div class="dock-pills">
        <div class="pill-group" id="quick-years"></div>
        <div class="pill-group" id="side-toggle">
          <button type="button" class="pill-btn" data-side="both" aria-pressed="true">Both Sides</button>
          <button type="button" class="pill-btn" data-side="E" aria-pressed="false">East Only</button>
          <button type="button" class="pill-btn" data-side="W" aria-pressed="false">West Only</button>
        </div>
      </div>
      <div id="walk-legend" class="walk-legend" aria-label="Trade colour key — click to spotlight"></div>
      <div id="shop-detail" class="shop-detail" aria-live="polite">
        <span style="color:var(--ink-muted);">Hover any shopfront below for an instant readout, or click to pin it and open its 1744–2026 timeline.</span>
      </div>
    </section>

    <section id="sec-east" class="side-section" aria-label="East Side Elevation">
      <div class="side-header">
        <h2>East Side — “Left Side Down from Newport Bridge” (Nos.1 → 33)</h2>
        <span class="side-dir">NORTH (Bridge / Old Green) → SOUTH (Westgate Square)</span>
      </div>
      <div class="street-scroll">
        <div id="facade-east" class="facade-row"></div>
      </div>
    </section>

    <section id="sec-west" class="side-section" aria-label="West Side Elevation">
      <div class="side-header">
        <h2>West Side — “Left Side Up from Bridge Street” (Nat. Provincial Bank &amp; Nos.34 → 84)</h2>
        <span class="side-dir">SOUTH (Westgate / Bridge St) → NORTH (Shaftesbury St)</span>
      </div>
      <div class="street-scroll">
        <div id="facade-west" class="facade-row"></div>
      </div>
    </section>

    <footer style="border-block-start: 3px double var(--rule); margin-block-start: 1.5rem; padding-block-start: 1rem; display:flex; flex-wrap:wrap; justify-content:space-between; gap:1rem; font-family:var(--font-sans); font-size:0.8rem; color:var(--ink-muted);">
      <span><strong>Newport Cornucopia</strong> · Supplement III: Walk Down Newport High Street (1844–2026)</span>
      <a href="./index.html" style="color:var(--accent); font-weight:700; text-decoration:none;">← Return to Main Broadsheet Report</a>
    </footer>
  </main>

  <script src="./js/tapestry_data.js"></script>
  <script>
    const D = window.TAPESTRY_DATA;
    const LANDMARKS = {landmarks_json};
    const CODE_COLORS = [
      "#7C1F16", "#A65A2A", "#C89632", "#2E6B6E", "#274059",
      "#6E5073", "#547D58", "#C86446", "#DF8A3B", "#1B5742",
      "#C84B39", "#B8944A", "#687886", "#8C8273", "#B8AF9E", "#D8CFC0"
    ];
    const SHORT_SECTOR = [
      "Apparel", "Hardware", "Grocery", "Specialist", "Finance",
      "Civic / Press", "Health", "Charity", "Dining", "Pub / Inn", "Vacant"
    ];
    const LEGEND_LABELS = [
      [0, "Apparel"], [2, "Food & Grocery"], [1, "Home & Craft"], [3, "Specialist Retail"],
      [4, "Finance & Legal"], [5, "Civic & Press"], [6, "Health & Salons"],
      [7, "Charity & Betting"], [8, "Cafes & Dining"], [9, "Pubs & Music"], [10, "Vacant"]
    ];
    let activeSectorFilter = null;
    let pinnedDetailHtml = null;

    function shortWindowTrade(occ, code) {{
      if (code === 10) return "TO LET";
      if (occ) {{
        const parts = occ.split(/\\s*(?:\\||·)\\s*/).map(s => s.trim()).filter(Boolean);
        if (parts.length >= 2) {{
          let t = parts[1].replace(/\\(.*?\\)/g, '').replace(/\\b(and|&)\\b.*/i, '').trim();
          t = t.replace(/[,;]+$/, '').trim();
          if (t.length >= 3 && t.length <= 18 && !/^upstairs|^chambers|^mrs|^mr\\b/i.test(t)) {{
            return t;
          }}
          if (t.length > 18) {{
            const firstWords = t.split(/\\s+/).slice(0, 2).join(' ').replace(/\\s+(of|to|in|for|the|at)$/i, '');
            if (firstWords.length <= 18) return firstWords;
          }}
        }}
      }}
      return SHORT_SECTOR[code] || "";
    }}

    const slider = document.getElementById('dial-slider');
    const yrBig = document.getElementById('yr-big');
    const eraTag = document.getElementById('era-tag');
    const dockStats = document.getElementById('dock-stats');
    const quickWrap = document.getElementById('quick-years');
    const shopDetail = document.getElementById('shop-detail');
    const facadeEast = document.getElementById('facade-east');
    const facadeWest = document.getElementById('facade-west');
    const playBtn = document.getElementById('play-walk');
    const walkYrInput = document.getElementById('walk-year-input');
    const walkYrGo = document.getElementById('walk-year-go');

    let playTimer = null;

    function hexVal(ch) {{
      const c = ch.charCodeAt(0);
      return c <= 57 ? c - 48 : c - 87;
    }}

    function eraName(y) {{
      if (y < 1870) return "Early / Mid-Victorian Market Town";
      if (y < 1901) return "Late-Victorian Port & Arcade Expansion";
      if (y < 1919) return "Edwardian Peak & WWI";
      if (y < 1940) return "Interwar Chain Tailors & Street Widening";
      if (y < 1971) return "Post-War Austerity to Mid-Century Boom";
      if (y < 1995) return "Post-1972 Old Green Clearance";
      if (y < 2015) return "Millennium Nightlife & Hospitality Wave";
      return "Modern Hospitality, Salons & Live Music";
    }}

    function lookupBlock(di, yr) {{
      const blks = D.blocks[di];
      for (let i = 0; i < blks.length; i++) {{
        if (yr >= blks[i][0] && yr <= blks[i][1]) return blks[i];
      }}
      return null;
    }}

    function shortSignName(occ) {{
      if (!occ) return "";
      let s = occ.split(' · ')[0].split('|')[0].split('(')[0].trim();
      s = s.replace(/\\s+/g, ' ');
      return s.length > 30 ? s.slice(0, 28) + '…' : s;
    }}

    function normKey(occ) {{
      return shortSignName(occ).toLowerCase().replace(/[^a-z0-9]+/g, '');
    }}

    // Build elevation units for a side in year yr:
    // - Omit unrecorded/inactive sub-plots (code 14/15) so non-existent 'a'/'b' plots never create false gaps
    // - Group contiguous Demolished plots (code 13) into one compact heritage clearance zone
    // - Group contiguous active plots sharing the same business into one wide multi-bay shopfront
    function buildSideUnits(sideChar, yr) {{
      const yi = yr - D.startYear;
      const units = [];
      let i = 0;
      while (i < D.doors.length) {{
        const d = D.doors[i];
        if (d.s !== sideChar) {{ i++; continue; }}

        const code = hexVal(D.sec[i][yi]);
        // Skip unrecorded/inactive plots (preserving any landmark lane after them)
        if (code === 14 || code === 15) {{
          if (LANDMARKS[d.a]) {{
            units.push({{ type: 'lane', name: LANDMARKS[d.a] }});
          }}
          i++;
          continue;
        }}

        const flg = hexVal(D.flg[i][yi]);
        const blk = lookupBlock(i, yr);
        const occ = blk ? blk[2] : (code === 13 ? "Demolished" : "");

        // Group contiguous Demolished plots (skipping any inactive sub-plots in between)
        if (code === 13) {{
          const group = [{{ di: i, addr: d.a, short: d.short, code, flg, occ, blk }}];
          let j = i;
          while (j + 1 < D.doors.length && D.doors[j + 1].s === sideChar) {{
            if (LANDMARKS[D.doors[j].a]) break;
            const nc = hexVal(D.sec[j + 1][yi]);
            if (nc === 13) {{
              j++;
              const nb = lookupBlock(j, yr);
              group.push({{ di: j, addr: D.doors[j].a, short: D.doors[j].short, code: 13, flg: 0, occ: nb ? nb[2] : "Demolished", blk: nb }});
            }} else if (nc === 14 || nc === 15) {{
              // Only absorb an inactive sub-plot if the next real plot is also demolished
              let k = j + 1;
              while (k < D.doors.length && D.doors[k].s === sideChar && !LANDMARKS[D.doors[k - 1].a] && (hexVal(D.sec[k][yi]) === 14 || hexVal(D.sec[k][yi]) === 15)) k++;
              if (k < D.doors.length && D.doors[k].s === sideChar && hexVal(D.sec[k][yi]) === 13) {{
                j++;
              }} else {{
                break;
              }}
            }} else {{
              break;
            }}
          }}
          const reasonMatch = occ.match(/\\(([^)]+)\\)/);
          const reason = reasonMatch ? reasonMatch[1] : "Road clearance";
          const addrLabel = group.length === 1 ? group[0].addr : `Nos.${{group[0].short}}–${{group[group.length - 1].short}}`;
          units.push({{
            type: 'cleared',
            group,
            code: 13,
            occ,
            blk,
            reason,
            addrLabel
          }});
          if (LANDMARKS[D.doors[j].a]) {{
            units.push({{ type: 'lane', name: LANDMARKS[D.doors[j].a] }});
          }}
          i = j + 1;
          continue;
        }}

        const key = (code <= 9 && occ) ? normKey(occ) : "";
        const group = [{{ di: i, addr: d.a, short: d.short, code, flg, occ, blk }}];
        let j = i;
        while (
          key &&
          !LANDMARKS[D.doors[j].a] &&
          j + 1 < D.doors.length &&
          D.doors[j + 1].s === sideChar
        ) {{
          const nc = hexVal(D.sec[j + 1][yi]);
          const nb = lookupBlock(j + 1, yr);
          const nocc = nb ? nb[2] : "";
          if (nc === code && normKey(nocc) === key) {{
            j++;
            group.push({{ di: j, addr: D.doors[j].a, short: D.doors[j].short, code: nc, flg: hexVal(D.flg[j][yi]), occ: nocc, blk: nb }});
          }} else {{
            break;
          }}
        }}

        units.push({{
          type: 'bldg',
          group,
          code,
          flg,
          occ,
          blk,
          sign: shortSignName(occ),
          addrLabel: group.length === 1 ? group[0].addr : (group[0].short === '7' && group[group.length - 1].short === '7-8' ? 'Nos.7–8' : `${{group[0].addr}}–${{group[group.length - 1].short}}`),
          shortRange: group.length === 1 ? group[0].short : (group[0].short === '7' && group[group.length - 1].short === '7-8' ? '7–8' : `${{group[0].short}}–${{group[group.length - 1].short}}`)
        }});

        const lastAddr = D.doors[j].a;
        if (LANDMARKS[lastAddr]) {{
          units.push({{ type: 'lane', name: LANDMARKS[lastAddr] }});
        }}
        i = j + 1;
      }}
      return units;
    }}

    function renderSide(container, units, yr) {{
      container.innerHTML = '';
      units.forEach(u => {{
        if (u.type === 'lane') {{
          const lane = document.createElement('div');
          lane.className = 'lane-gap';
          lane.title = u.name;
          lane.innerHTML = `<span class="lane-text">${{u.name}}</span>`;
          container.appendChild(lane);
          return;
        }}

        if (u.type === 'cleared') {{
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'cleared-zone';
          const wPx = Math.min(260, 128 + u.group.length * 16);
          btn.style.width = wPx + 'px';
          btn.innerHTML = `
            <span class="cleared-badge">Cleared Site (${{u.group.length}} ${{u.group.length === 1 ? 'plot' : 'plots'}})</span>
            <span class="cleared-nos">${{u.addrLabel}}</span>
            <span class="cleared-why">${{u.reason}}</span>
          `;
          btn.addEventListener('click', () => {{
            const firstAddr = u.group[0].addr;
            shopDetail.innerHTML = `
              <div>
                <span style="display:inline-block;width:11px;height:11px;border-radius:2px;background:#8C8273;margin-right:6px;"></span>
                <strong>${{u.addrLabel}} in ${{yr}}</strong> — Permanently cleared (${{u.reason}})
              </div>
              <a href="./index.html#door=${{encodeURIComponent(firstAddr)}}" style="color:var(--accent); font-weight:700; text-decoration:none; white-space:nowrap;">View pre-clearance history for ${{firstAddr}} →</a>
            `;
          }});
          container.appendChild(btn);
          return;
        }}

        const bays = u.group.length;
        const widthPx = bays === 1 ? 90 : bays * 90 + (bays - 1) * 3;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.style.width = widthPx + 'px';

        const isVac = u.code === 10;
        const isDim = activeSectorFilter !== null && u.code !== activeSectorFilter;
        btn.className = 'shop-bldg' + (isVac ? ' is-vacant' : '') + (isDim ? ' is-dimmed' : '');
        const col = CODE_COLORS[u.code];
        const upperWins = Array.from({{ length: Math.min(bays * 2, 8) }}, () => '<span class="upper-win"></span>').join('');
        const hasAwning = [0, 2, 8, 9].includes(u.code);
        const signTxt = isVac ? 'VACANT' : (u.sign || D.codes[u.code]);
        const winLbl = shortWindowTrade(u.occ, u.code);
        const groundWindows = bays >= 2
          ? `<span class="shop-win">${{winLbl}}</span><span class="shop-door"></span><span class="shop-win">${{SHORT_SECTOR[u.code] || ''}}</span>`
          : `<span class="shop-win">${{winLbl}}</span><span class="shop-door"></span>`;
        btn.innerHTML = `
          <div class="bldg-roof"></div>
          <div class="bldg-upper">${{upperWins}}</div>
          <div class="bldg-fascia" style="background:${{col}};">${{signTxt}}</div>
          ${{hasAwning ? `<div class="bldg-awning" style="background-color:${{col}};"></div>` : ''}}
          <div class="bldg-ground">${{groundWindows}}</div>
          <div class="bldg-num">${{u.shortRange}}${{bays > 1 ? ` (${{bays}} plots)` : ''}}</div>
        `;

        const secName = D.codes[u.code];
        const spanTxt = u.blk ? (u.blk[0] === u.blk[1] ? `${{u.blk[0]}}` : `${{u.blk[0]}}–${{u.blk[1]}}`) : `${{yr}}`;
        const firstAddr = u.group[0].addr;
        const detailHtml = `
          <div>
            <span style="display:inline-block;width:11px;height:11px;border-radius:2px;background:${{CODE_COLORS[u.code]}};margin-right:6px;"></span>
            <strong>${{u.addrLabel}} in ${{yr}}</strong> — ${{u.occ}}
            <span style="color:var(--ink-muted); font-size:0.78rem;">(${{secName}} · span ${{spanTxt}})</span>
          </div>
          <a href="./index.html#door=${{encodeURIComponent(firstAddr)}}" style="color:var(--accent); font-weight:700; text-decoration:none; white-space:nowrap;">Full 1744–2026 history for ${{firstAddr}} →</a>
        `;
        btn.addEventListener('mouseenter', () => {{ shopDetail.innerHTML = detailHtml; }});
        btn.addEventListener('focus', () => {{ shopDetail.innerHTML = detailHtml; }});
        btn.addEventListener('mouseleave', () => {{ if (pinnedDetailHtml) shopDetail.innerHTML = pinnedDetailHtml; }});
        btn.addEventListener('click', () => {{
          pinnedDetailHtml = detailHtml;
          shopDetail.innerHTML = detailHtml;
        }});
        container.appendChild(btn);
      }});
    }}

    function renderYear(yr) {{
      yrBig.textContent = yr;
      if (walkYrInput) walkYrInput.value = yr;
      eraTag.textContent = eraName(yr);
      const eastUnits = buildSideUnits('E', yr);
      const westUnits = buildSideUnits('W', yr);
      renderSide(facadeEast, eastUnits, yr);
      renderSide(facadeWest, westUnits, yr);

      // Stats
      const yi = yr - D.startYear;
      let act = 0, vac = 0, dem = 0;
      for (let i = 0; i < D.doors.length; i++) {{
        const c = hexVal(D.sec[i][yi]);
        if (c <= 9) act++;
        else if (c === 10) vac++;
        else if (c === 13) dem++;
      }}
      dockStats.textContent = `Active Frontages: ${{act}} · Vacant: ${{vac}} · Demolished: ${{dem}}`;

      Array.from(quickWrap.children).forEach(b =>
        b.setAttribute('aria-pressed', Number(b.textContent) === yr ? 'true' : 'false')
      );
    }}

    function stopPlay() {{
      if (playTimer) {{ clearInterval(playTimer); playTimer = null; }}
      playBtn.textContent = '▶ Play 1850–2026';
      playBtn.setAttribute('aria-pressed', 'false');
    }}

    playBtn.addEventListener('click', () => {{
      if (playTimer) {{ stopPlay(); return; }}
      let cur = Number(slider.value);
      if (cur >= 2026) cur = 1850;
      playBtn.textContent = '⏸ Pause';
      playBtn.setAttribute('aria-pressed', 'true');
      playTimer = setInterval(() => {{
        cur += 1;
        if (cur > 2026) {{ stopPlay(); return; }}
        slider.value = cur;
        renderYear(cur);
      }}, 220);
    }});

    const QUICK = [1850, 1885, 1910, 1938, 1960, 1973, 1988, 2003, 2026];
    QUICK.forEach(y => {{
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'pill-btn';
      b.textContent = y;
      b.addEventListener('click', () => {{
        stopPlay();
        slider.value = y;
        renderYear(y);
      }});
      quickWrap.appendChild(b);
    }});

    document.querySelectorAll('#side-toggle .pill-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        const s = btn.dataset.side;
        document.querySelectorAll('#side-toggle .pill-btn').forEach(b =>
          b.setAttribute('aria-pressed', b === btn ? 'true' : 'false')
        );
        document.getElementById('sec-east').style.display = (s === 'both' || s === 'E') ? '' : 'none';
        document.getElementById('sec-west').style.display = (s === 'both' || s === 'W') ? '' : 'none';
      }});
    }});

    slider.addEventListener('input', () => {{
      stopPlay();
      renderYear(Number(slider.value));
    }});

    function jumpToInputYear() {{
      stopPlay();
      const y = Math.max(1844, Math.min(2026, Number(walkYrInput.value) || 1938));
      slider.value = y;
      renderYear(y);
      history.replaceState(null, '', `#year=${{y}}`);
    }}
    if (walkYrGo && walkYrInput) {{
      walkYrGo.addEventListener('click', jumpToInputYear);
      walkYrInput.addEventListener('keydown', e => {{
        if (e.key === 'Enter') jumpToInputYear();
      }});
    }}

    const legendWrap = document.getElementById('walk-legend');
    function renderLegendBar() {{
      legendWrap.innerHTML = '<span style="font-family:var(--font-mono);font-size:0.68rem;font-weight:700;color:var(--ink-muted);text-transform:uppercase;">Filter:</span>';
      LEGEND_LABELS.forEach(([code, lbl]) => {{
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'wleg-btn';
        b.setAttribute('aria-pressed', activeSectorFilter === code ? 'true' : 'false');
        b.innerHTML = `<span class="wleg-swatch" style="background:${{CODE_COLORS[code]}};"></span>${{lbl}}`;
        b.addEventListener('click', () => {{
          activeSectorFilter = (activeSectorFilter === code) ? null : code;
          renderLegendBar();
          renderYear(Number(slider.value));
        }});
        legendWrap.appendChild(b);
      }});
    }}
    renderLegendBar();

    const initHash = new URLSearchParams(window.location.hash.replace(/^#/, '')).get('year');
    const initYr = initHash ? Math.max(1844, Math.min(2026, Number(initHash) || 1938)) : 1938;
    slider.value = initYr;
    renderYear(initYr);
  </script>
</body>
</html>
"""
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"✔ Built {HTML_OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    build_walk_html()
