#!/usr/bin/env python3
"""
Builds Supplement II: Trade Reincarnation Flow (flows.html) and its compact
data bundle (js/flows_data.js) — an interactive plot-by-plot Sankey / Alluvial
diagram tracing what every Newport High Street doorway became across eras.
"""

import csv
import json
import re
from pathlib import Path
from parse_and_analyze import DEMOLISHED_PLOTS

BASE_DIR = Path("/Users/robgale/Documents/Newport High Street Report")
ROWS_CSV = BASE_DIR / "data" / "classified_plot_years.csv"
STATS_JSON = BASE_DIR / "data" / "summary_stats.json"
JS_OUT = BASE_DIR / "js" / "flows_data.js"
HTML_OUT = BASE_DIR / "flows.html"

SNAPSHOT_YEARS = [1860, 1910, 1960, 2026]

SECTOR_ORDER = [
    "Apparel, Drapery & Footwear",
    "Food, Grocery & Provisions",
    "Home, Hardware & Craft Makers",
    "Specialist Retail, Print & Luxury",
    "Finance, Legal & Professional",
    "Civic, Postal, Media & Utilities",
    "Health, Optical & Personal Care",
    "Charity, Discount & Betting",
    "Cafes, Dining & Fast Food",
    "Pubs, Inns, Hotels & Nightlife",
    "Vacant",
    "Market/Residential",
    "Demolished",
    "Unrecorded",
]

SHORT_LABELS = {
    "Apparel, Drapery & Footwear": "Apparel & Footwear",
    "Food, Grocery & Provisions": "Food & Grocery",
    "Home, Hardware & Craft Makers": "Home & Hardware",
    "Specialist Retail, Print & Luxury": "Specialist Retail",
    "Finance, Legal & Professional": "Finance & Legal",
    "Civic, Postal, Media & Utilities": "Civic, Post & Press",
    "Health, Optical & Personal Care": "Health & Salons",
    "Charity, Discount & Betting": "Charity & Betting",
    "Cafes, Dining & Fast Food": "Cafes & Dining",
    "Pubs, Inns, Hotels & Nightlife": "Pubs, Music & Hotels",
    "Vacant": "Vacant Shopfront",
    "Market/Residential": "Market / Residential",
    "Demolished": "Demolished Plot",
    "Unrecorded": "Unrecorded / Sub-plot",
}


def clean_addr(addr: str) -> str:
    return re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", addr.strip())


def norm_state(sec: str) -> str:
    if sec in SECTOR_ORDER:
        return sec
    if sec in ("Blank", "Unknown", "Rebuilding"):
        return "Unrecorded" if sec != "Rebuilding" else "Vacant"
    return "Unrecorded"


def build_flows_data():
    with open(STATS_JSON, encoding="utf-8") as f:
        stats = json.load(f)

    doors = []
    for c in stats["column_metadata"]:
        a = clean_addr(c["address"])
        if a == "Prince's Chambers":
            continue
        doors.append({"a": a, "s": "East" if c["side"] == "East" else "West"})
    addr_set = {d["a"] for d in doors}

    # Map addr -> {yr: [sector_idx, occupant_text]}
    sec_to_idx = {s: i for i, s in enumerate(SECTOR_ORDER)}
    by_addr = {d["a"]: {} for d in doors}

    with open(ROWS_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            yr = int(r["Year"])
            if yr not in SNAPSHOT_YEARS:
                continue
            a = clean_addr(r["Address"])
            if a not in addr_set:
                continue
            sec = norm_state(r["Macro_Sector_or_State"])
            occ = r["Primary_Occupant"].strip()
            if not occ:
                if sec == "Demolished":
                    occ = "Demolished plot"
                elif sec == "Vacant":
                    occ = "Vacant"
                else:
                    occ = "Unrecorded"
            by_addr[a][yr] = [sec_to_idx[sec], occ]

    # Normalize DEMOLISHED_PLOTS keys to match clean_addr (No.1, No.71, etc.)
    dem_clean = {clean_addr(k): v for k, v in DEMOLISHED_PLOTS.items()}

    # Build compact per-door record: [addr, side_char, {yr: [sec_idx, occ]}]
    records = []
    for d in doors:
        a = d["a"]
        rec = {"a": a, "s": d["s"][0], "y": {}}
        dem_info = dem_clean.get(a)
        for yr in SNAPSHOT_YEARS:
            if yr in by_addr[a]:
                rec["y"][str(yr)] = by_addr[a][yr]
            elif dem_info and yr >= dem_info[0]:
                rec["y"][str(yr)] = [sec_to_idx["Demolished"], f"Demolished ({dem_info[1]})"]
            else:
                rec["y"][str(yr)] = [sec_to_idx["Unrecorded"], "Unrecorded / sub-plot"]
        records.append(rec)

    payload = {
        "years": SNAPSHOT_YEARS,
        "sectors": SECTOR_ORDER,
        "shortLabels": [SHORT_LABELS[s] for s in SECTOR_ORDER],
        "doors": records,
    }

    JS_OUT.parent.mkdir(parents=True, exist_ok=True)
    js_text = "window.FLOWS_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    JS_OUT.write_text(js_text, encoding="utf-8")
    print(f"✔ Built {JS_OUT} ({len(js_text):,} bytes, {len(records)} doors across {SNAPSHOT_YEARS})")


def build_flows_html():
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Trade Reincarnation Flow (1860–2026) — Newport Cornucopia</title>
  <meta name="description" content="Trace plot-by-plot what every vanished trade on Newport High Street turned into across 1860, 1910, 1960, and 2026.">
  <meta property="og:type" content="article">
  <meta property="og:url" content="https://hs.newportcornucopia.co.uk/flows.html">
  <meta property="og:title" content="Trade Reincarnation: What Newport’s Vanished Shops Turned Into">
  <meta property="og:description" content="Interactive Sankey flow tracing all 114 Newport High Street doorways across 1910, 1960, and 2026.">
  <meta property="og:image" content="https://hs.newportcornucopia.co.uk/social/card_01_clothes_extinction.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700;900&family=JetBrains+Mono:wght@500;600;700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Playfair+Display:ital,wght@0,700;0,800;0,900;1,400&family=Plus+Jakarta+Sans:wght@400;600;700;800&family=UnifrakturMaguntia&display=swap" rel="stylesheet">
  <style>
    :root {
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
    }

    *, *::before, *::after { box-sizing: border-box; }
    html { background-color: #dfd4be; color: var(--ink); }
    body {
      margin: 0;
      padding: clamp(0.5rem, 1.8vw, 1.5rem);
      font-family: var(--font-body);
      line-height: 1.65;
    }
    .broadsheet {
      max-inline-size: 92rem;
      margin-inline: auto;
      background-color: var(--paper);
      border: 1px solid var(--rule);
      box-shadow: 0 18px 45px rgba(29, 25, 20, 0.18);
      padding: clamp(1rem, 2.5vw, 2.25rem);
      position: relative;
    }
    .broadsheet::before {
      content: "";
      position: absolute;
      inset: 0.45rem;
      border: 1px solid var(--rule-light);
      pointer-events: none;
    }

    /* Edition Switcher Bar */
    .edition-bar {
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
    }
    .edition-tabs { display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; }
    .edition-label {
      font-family: var(--font-mono);
      font-size: 0.7rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--ink-muted);
      margin-inline-end: 0.25rem;
    }
    .edition-tab {
      text-decoration: none;
      font-weight: 700;
      color: var(--ink);
      padding: 0.3rem 0.72rem;
      border-radius: 3px;
      border: 1px solid var(--rule-light);
      background: var(--paper-card);
    }
    .edition-tab:hover { border-color: var(--accent); color: var(--accent); }
    .edition-tab.is-active { background: var(--accent); color: #fff; border-color: var(--accent); }

    .masthead {
      text-align: center;
      border-block-end: 3px double var(--rule);
      padding-block-end: 1.1rem;
      margin-block-end: 1.25rem;
    }
    .masthead-kicker {
      font-family: var(--font-sans);
      font-size: 0.74rem;
      font-weight: 800;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: var(--accent);
      margin: 0 0 0.3rem;
    }
    .headline {
      font-family: var(--font-headline);
      font-size: clamp(1.65rem, 3.2vw, 2.5rem);
      font-weight: 900;
      line-height: 1.12;
      margin: 0 auto 0.45rem;
    }
    .deck {
      font-size: clamp(0.92rem, 1.15vw, 1.04rem);
      color: var(--ink-muted);
      max-inline-size: 56rem;
      margin: 0 auto;
      font-style: italic;
    }

    /* Controls */
    .controls-panel {
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-radius: 4px;
      padding: 0.85rem 1rem;
      margin-block-end: 1rem;
      display: grid;
      gap: 0.65rem;
    }
    .ctrl-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem;
    }
    .ctrl-label {
      font-family: var(--font-sans);
      font-size: 0.74rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ink-muted);
      margin-inline-end: 0.25rem;
    }
    .pill-btn {
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 700;
      background: var(--paper);
      color: var(--ink);
      border: 1px solid var(--rule-light);
      padding: 0.34rem 0.72rem;
      border-radius: 3px;
      cursor: pointer;
    }
    .pill-btn:hover { border-color: var(--accent); color: var(--accent); }
    .pill-btn[aria-pressed="true"] { background: var(--accent); color: #fff; border-color: var(--accent); }

    /* Sankey Container */
    .sankey-stage {
      background: var(--paper-card);
      border: 1px solid var(--rule);
      border-radius: 4px;
      padding: 0.75rem;
      overflow-x: auto;
    }
    svg.sankey-svg {
      display: block;
      margin-inline: auto;
      inline-size: 100%;
      min-inline-size: 54rem;
      block-size: auto;
    }
    .flow-link {
      fill: none;
      transition: stroke-opacity 0.14s ease;
      cursor: pointer;
    }
    .flow-node { cursor: pointer; }
    .flow-node rect { transition: opacity 0.14s ease; }

    /* Doorway Detail Drawer */
    .detail-panel {
      margin-block-start: 1rem;
      background: var(--paper-card);
      border: 1px solid var(--rule);
      border-inline-start: 5px solid var(--accent-gold);
      border-radius: 4px;
      padding: 1rem 1.15rem;
    }
    .detail-head {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.6rem;
      margin-block-end: 0.75rem;
    }
    .detail-title {
      font-family: var(--font-headline);
      font-size: 1.18rem;
      font-weight: 800;
      margin: 0;
    }
    .door-cards {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(19rem, 1fr));
      gap: 0.55rem;
      max-block-size: 24rem;
      overflow-y: auto;
      padding-inline-end: 0.2rem;
    }
    .door-card {
      background: var(--paper);
      border: 1px solid var(--rule-light);
      border-radius: 3px;
      padding: 0.6rem 0.75rem;
      font-family: var(--font-sans);
      font-size: 0.8rem;
    }
    .door-card-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-block-end: 0.3rem;
    }
    .door-addr {
      font-family: var(--font-mono);
      font-weight: 700;
      color: var(--accent);
      font-size: 0.82rem;
    }
    .door-link {
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--accent);
      text-decoration: none;
    }
    .door-link:hover { text-decoration: underline; }
    .door-journey {
      display: grid;
      gap: 0.2rem;
      color: var(--ink);
    }
    .dj-step {
      display: flex;
      gap: 0.45rem;
      align-items: baseline;
    }
    .dj-yr {
      font-family: var(--font-mono);
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--ink-muted);
      min-inline-size: 2.4rem;
    }
  </style>
</head>
<body>
  <main class="broadsheet">
    <nav class="edition-bar" aria-label="Newport Cornucopia Special Edition">
      <div class="edition-tabs">
        <span class="edition-label">Special Edition:</span>
        <a class="edition-tab" href="./index.html">← Main Broadsheet Report</a>
        <a class="edition-tab" href="./tapestry.html">Supplement I · Tapestry</a>
        <a class="edition-tab is-active" href="./flows.html" aria-current="page">Supplement II · Trade Reincarnation</a>
        <a class="edition-tab" href="./walk.html">Supplement III · Street Walk</a>
      </div>
      <span style="font-family:var(--font-mono); font-size:0.72rem; color:var(--ink-muted);">Plot-by-Plot Sankey · 114 Doorways</span>
    </nav>

    <header class="masthead">
      <p class="masthead-kicker">Newport Cornucopia · Special Supplement II</p>
      <h1 class="headline">Trade Reincarnation: What High Street’s Shops Became</h1>
      <p class="deck">Every ribbon below traces exact numbered doorways from one era to the next. Hover or click any band or trade block to inspect the exact shops—from tailors to pubs, and from the General Post Office to The Corn Exchange.</p>
    </header>

    <section class="controls-panel" aria-label="Era mode and story spotlights">
      <div class="ctrl-row" id="mode-bar">
        <span class="ctrl-label">Era Span:</span>
        <button type="button" class="pill-btn" data-mode="3era" aria-pressed="true">1910 → 1960 → 2026 (Flagship)</button>
        <button type="button" class="pill-btn" data-mode="4era" aria-pressed="false">1860 → 1910 → 1960 → 2026 (4 Eras)</button>
      </div>
      <div class="ctrl-row" id="story-bar">
        <span class="ctrl-label">Featured Stories:</span>
        <button type="button" class="pill-btn" data-story="apparel1960">Where did 1960’s Clothes Shops go?</button>
        <button type="button" class="pill-btn" data-story="civicToPub">How Press &amp; Post became Live Music</button>
        <button type="button" class="pill-btn" data-story="demolished">All 32 Demolished Plots</button>
        <button type="button" class="pill-btn" data-story="pubs2026">Origins of 2026’s Pubs &amp; Venues</button>
        <button type="button" class="pill-btn" data-story="clear">Show All Flows</button>
      </div>
    </section>

    <div class="sankey-stage">
      <svg id="sankey-svg" class="sankey-svg" viewBox="0 0 1360 740" role="img" aria-label="Interactive Sankey flow diagram of Newport High Street trades"></svg>
    </div>

    <section class="detail-panel" aria-live="polite">
      <div class="detail-head">
        <h2 id="detail-title" class="detail-title">Click any ribbon or trade block above to list its exact doorways</h2>
        <span id="detail-count" style="font-family:var(--font-mono); font-size:0.78rem; color:var(--accent); font-weight:700;"></span>
      </div>
      <div id="door-cards" class="door-cards">
        <div style="font-family:var(--font-sans); font-size:0.84rem; color:var(--ink-muted);">
          Try clicking one of the <strong>Featured Stories</strong> above—such as <em>Where did 1960’s Clothes Shops go?</em>—or click any curved ribbon on the diagram to see every individual shopfront that made that journey.
        </div>
      </div>
    </section>

    <footer style="border-block-start: 3px double var(--rule); margin-block-start: 1.5rem; padding-block-start: 1rem; display:flex; flex-wrap:wrap; justify-content:space-between; gap:1rem; font-family:var(--font-sans); font-size:0.8rem; color:var(--ink-muted);">
      <span><strong>Newport Cornucopia</strong> · Supplement II: Trade Reincarnation Flow (1860–2026)</span>
      <a href="./index.html" style="color:var(--accent); font-weight:700; text-decoration:none;">← Return to Main Broadsheet Report</a>
    </footer>
  </main>

  <script src="./js/flows_data.js"></script>
  <script>
    const F = window.FLOWS_DATA;
    const COLORS = [
      "#7C1F16", // 0 Apparel
      "#C89632", // 1 Food
      "#A65A2A", // 2 Home
      "#2E6B6E", // 3 Specialist
      "#274059", // 4 Finance
      "#6E5073", // 5 Civic/Post/Press
      "#547D58", // 6 Health
      "#C86446", // 7 Charity
      "#DF8A3B", // 8 Cafes
      "#1B5742", // 9 Pubs/Music
      "#D94E3B", // 10 Vacant
      "#7A8B99", // 11 Market/Res
      "#8C8273", // 12 Demolished
      "#CFC5B2"  // 13 Unrecorded
    ];

    const ERA_LABELS = {
      1860: "1860 · Victorian Market Street",
      1910: "1910 · Edwardian Peak",
      1960: "1960 · Mid-Century Multiples",
      2026: "2026 · Modern High Street"
    };

    let currentMode = '3era';
    let activeFilter = null; // { type: 'node'|'link'|'story', ... }

    const svg = document.getElementById('sankey-svg');
    const detailTitle = document.getElementById('detail-title');
    const detailCount = document.getElementById('detail-count');
    const doorCards = document.getElementById('door-cards');

    function getYears() {
      return currentMode === '3era' ? [1910, 1960, 2026] : [1860, 1910, 1960, 2026];
    }

    function renderDoorList(title, doors, yrs) {
      detailTitle.textContent = title;
      detailCount.textContent = `${doors.length} ${doors.length === 1 ? 'doorway' : 'doorways'}`;
      if (!doors.length) {
        doorCards.innerHTML = '<div style="font-family:var(--font-sans); font-size:0.84rem; color:var(--ink-muted);">No doorways match this selection.</div>';
        return;
      }
      doorCards.innerHTML = doors.map(d => {
        const steps = yrs.map(yr => {
          const [sIdx, occ] = d.y[String(yr)];
          const col = COLORS[sIdx];
          return `<div class="dj-step">
            <span class="dj-yr">${yr}</span>
            <span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:${col};flex:none;margin-top:4px;"></span>
            <span>${occ} <span style="color:var(--ink-muted);font-size:0.72rem;">(${F.shortLabels[sIdx]})</span></span>
          </div>`;
        }).join('');
        return `<div class="door-card">
          <div class="door-card-top">
            <span class="door-addr">${d.a} (${d.s === 'E' ? 'East' : 'West'})</span>
            <a class="door-link" href="./index.html#door=${encodeURIComponent(d.a)}">Full history →</a>
          </div>
          <div class="door-journey">${steps}</div>
        </div>`;
      }).join('');
    }

    function buildSankey() {
      const yrs = getYears();
      const W = 1360;
      const H = 740;
      const PAD_X = 185;
      const PAD_TOP = 54;
      const PAD_BOT = 24;
      const NODE_W = 20;
      const GAP_Y = 7;

      const usableH = H - PAD_TOP - PAD_BOT;
      const nCols = yrs.length;
      const colX = yrs.map((_, i) => PAD_X + (i * (W - 2 * PAD_X - NODE_W)) / (nCols - 1));

      // Compute nodes per column
      const colNodes = yrs.map((yr, ci) => {
        const counts = new Map();
        F.doors.forEach(d => {
          const sIdx = d.y[String(yr)][0];
          counts.set(sIdx, (counts.get(sIdx) || 0) + 1);
        });
        const activeSectors = [];
        for (let s = 0; s < F.sectors.length; s++) {
          if (counts.has(s)) activeSectors.push({ s, count: counts.get(s) });
        }
        const totalGap = Math.max(0, activeSectors.length - 1) * GAP_Y;
        const pxPerPlot = (usableH - totalGap) / F.doors.length;

        let curY = PAD_TOP;
        const nodeMap = new Map();
        activeSectors.forEach(item => {
          const h = Math.max(3, item.count * pxPerPlot);
          nodeMap.set(item.s, {
            ci, yr, s: item.s, count: item.count,
            x: colX[ci], y: curY, h,
            outOff: curY, inOff: curY
          });
          curY += h + GAP_Y;
        });
        return { yr, nodeMap, pxPerPlot };
      });

      // Compute links between adjacent columns
      const links = [];
      for (let ci = 0; ci < nCols - 1; ci++) {
        const yA = yrs[ci];
        const yB = yrs[ci + 1];
        const pairMap = new Map();
        F.doors.forEach(d => {
          const sA = d.y[String(yA)][0];
          const sB = d.y[String(yB)][0];
          const key = `${sA}-${sB}`;
          if (!pairMap.has(key)) pairMap.set(key, { ci, yA, yB, sA, sB, doors: [] });
          pairMap.get(key).doors.push(d);
        });

        const sortedPairs = Array.from(pairMap.values()).sort((a, b) => a.sA - b.sA || a.sB - b.sB);
        sortedPairs.forEach(p => {
          const nA = colNodes[ci].nodeMap.get(p.sA);
          const nB = colNodes[ci + 1].nodeMap.get(p.sB);
          const hA = p.doors.length * colNodes[ci].pxPerPlot;
          const hB = p.doors.length * colNodes[ci + 1].pxPerPlot;
          const y0 = nA.outOff + hA / 2;
          const y1 = nB.inOff + hB / 2;
          nA.outOff += hA;
          nB.inOff += hB;
          links.push({
            ...p,
            x0: nA.x + NODE_W,
            y0,
            x1: nB.x,
            y1,
            sw: Math.max(1.5, (hA + hB) / 2)
          });
        });
      }

      // Determine highlighted state for each link
      function linkMatchesFilter(lk) {
        if (!activeFilter) return true;
        if (activeFilter.type === 'link') {
          return lk.ci === activeFilter.ci && lk.sA === activeFilter.sA && lk.sB === activeFilter.sB;
        }
        if (activeFilter.type === 'node') {
          return (lk.ci === activeFilter.ci && lk.sA === activeFilter.s) ||
                 (lk.ci + 1 === activeFilter.ci && lk.sB === activeFilter.s);
        }
        if (activeFilter.type === 'story') {
          if (activeFilter.story === 'apparel1960') return lk.yA === 1960 && lk.sA === 0;
          if (activeFilter.story === 'civicToPub') return lk.yA === 1960 && lk.sA === 5 && lk.sB === 9;
          if (activeFilter.story === 'demolished') return lk.yB === 2026 && lk.sB === 12;
          if (activeFilter.story === 'pubs2026') return lk.yB === 2026 && lk.sB === 9;
        }
        return true;
      }

      let out = [];
      // Column era headers
      colNodes.forEach((col, ci) => {
        out.push(`<text x="${colX[ci] + NODE_W / 2}" y="26" text-anchor="middle" style="font-family:'Playfair Display',Georgia,serif; font-size:15px; font-weight:800; fill:#1D1914;">${ERA_LABELS[col.yr]}</text>`);
      });

      // Links
      links.forEach((lk, idx) => {
        const match = linkMatchesFilter(lk);
        const mx = (lk.x0 + lk.x1) / 2;
        const dPath = `M ${lk.x0.toFixed(1)},${lk.y0.toFixed(1)} C ${mx.toFixed(1)},${lk.y0.toFixed(1)} ${mx.toFixed(1)},${lk.y1.toFixed(1)} ${lk.x1.toFixed(1)},${lk.y1.toFixed(1)}`;
        const col = COLORS[lk.sA];
        const op = activeFilter ? (match ? 0.78 : 0.06) : 0.34;
        out.push(`<path class="flow-link" data-link-idx="${idx}" d="${dPath}" stroke="${col}" stroke-width="${lk.sw.toFixed(1)}" stroke-opacity="${op}">
          <title>${F.shortLabels[lk.sA]} (${lk.yA}) → ${F.shortLabels[lk.sB]} (${lk.yB}): ${lk.doors.length} plots</title>
        </path>`);
      });

      // Nodes & labels
      colNodes.forEach((col, ci) => {
        col.nodeMap.forEach(n => {
          const isLeft = ci === 0;
          const isRight = ci === nCols - 1;
          const lx = isLeft ? n.x - 8 : (isRight ? n.x + NODE_W + 8 : n.x + NODE_W + 6);
          const anch = isLeft ? "end" : "start";
          const colHex = COLORS[n.s];
          out.push(`<g class="flow-node" data-ci="${ci}" data-s="${n.s}">
            <rect x="${n.x.toFixed(1)}" y="${n.y.toFixed(1)}" width="${NODE_W}" height="${n.h.toFixed(1)}" rx="2" fill="${colHex}" stroke="#FAF6EC" stroke-width="1"/>
            <text x="${lx.toFixed(1)}" y="${(n.y + n.h / 2 + 4).toFixed(1)}" text-anchor="${anch}" style="font-family:'Plus Jakarta Sans',sans-serif; font-size:11px; font-weight:700; fill:#1D1914;">${F.shortLabels[n.s]} <tspan style="font-family:'JetBrains Mono',monospace; font-size:10px; fill:#5A4E3F;">(${n.count})</tspan></text>
          </g>`);
        });
      });

      svg.innerHTML = out.join('');

      // Attach listeners
      svg.querySelectorAll('.flow-link').forEach(el => {
        el.addEventListener('click', () => {
          const lk = links[Number(el.dataset.linkIdx)];
          activeFilter = { type: 'link', ci: lk.ci, sA: lk.sA, sB: lk.sB };
          clearStoryBtns();
          buildSankey();
          renderDoorList(`${F.shortLabels[lk.sA]} (${lk.yA}) → ${F.shortLabels[lk.sB]} (${lk.yB})`, lk.doors, yrs);
        });
      });

      svg.querySelectorAll('.flow-node').forEach(el => {
        el.addEventListener('click', () => {
          const ci = Number(el.dataset.ci);
          const s = Number(el.dataset.s);
          const yr = yrs[ci];
          activeFilter = { type: 'node', ci, s };
          clearStoryBtns();
          buildSankey();
          const matching = F.doors.filter(d => d.y[String(yr)][0] === s);
          renderDoorList(`All ${F.shortLabels[s]} Doorways in ${yr}`, matching, yrs);
        });
      });
    }

    function clearStoryBtns() {
      document.querySelectorAll('#story-bar .pill-btn').forEach(b => b.setAttribute('aria-pressed', 'false'));
    }

    document.querySelectorAll('#mode-bar .pill-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        currentMode = btn.dataset.mode;
        activeFilter = null;
        clearStoryBtns();
        document.querySelectorAll('#mode-bar .pill-btn').forEach(b => b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'));
        buildSankey();
      });
    });

    document.querySelectorAll('#story-bar .pill-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const story = btn.dataset.story;
        const yrs = getYears();
        clearStoryBtns();
        if (story === 'clear') {
          activeFilter = null;
          buildSankey();
          detailTitle.textContent = 'Click any ribbon or trade block above to list its exact doorways';
          detailCount.textContent = '';
          return;
        }
        btn.setAttribute('aria-pressed', 'true');
        activeFilter = { type: 'story', story };
        buildSankey();
        if (story === 'apparel1960') {
          renderDoorList('Where did 1960’s Clothes & Shoe Shops go by 2026?', F.doors.filter(d => d.y['1960'][0] === 0), yrs);
        } else if (story === 'civicToPub') {
          renderDoorList('Civic, Press & Post Buildings (1960) → Live Music & Pubs (2026)', F.doors.filter(d => d.y['1960'][0] === 5 && d.y['2026'][0] === 9), yrs);
        } else if (story === 'demolished') {
          renderDoorList('All 32 Historic Doorways Permanently Demolished by 2026', F.doors.filter(d => d.y['2026'][0] === 12), yrs);
        } else if (story === 'pubs2026') {
          renderDoorList('What 2026’s Pubs, Bars & Music Venues Used to Be', F.doors.filter(d => d.y['2026'][0] === 9), yrs);
        }
      });
    });

    buildSankey();
  </script>
</body>
</html>
"""
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"✔ Built {HTML_OUT} ({len(html):,} bytes)")


def main():
    build_flows_data()
    build_flows_html()


if __name__ == "__main__":
    main()
