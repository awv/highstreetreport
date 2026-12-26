#!/usr/bin/env python3
"""
Builds the unified, self-contained Newport Cornucopia Broadsheet Edition
at web/index.html — integrating the full flowing editorial report, all six
embedded high-res SVG plates, and the interactive time-machine & plot explorer.
"""

import csv
import json
import re
from pathlib import Path
from parse_and_analyze import classify_chunk, DEMOLISHED_PLOTS, LANDMARKS_AFTER, SECTORS

BASE_DIR = Path("/Users/robgale/Documents/Newport High Street Report")
CSV_PATH = BASE_DIR / "data" / "master_list.csv"
STATS_PATH = BASE_DIR / "data" / "summary_stats.json"
WEB_OUT = BASE_DIR / "index.html"

BENCHMARK_YEARS = [1850, 1885, 1910, 1938, 1960, 1985, 2005, 2026]


def extract_rich_snapshots():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    cols = []
    side = "East"
    for i, h in enumerate(rows[1]):
        if i < 2:
            continue
        if i < len(rows[0]) and "Left side up" in rows[0][i]:
            side = "West"
        h_clean = h.strip()
        if h_clean:
            cols.append((i, h_clean, side))
        elif i == 95:
            cols.append((i, "Prince's Chambers", side))

    snaps = {}
    for r in rows[2:]:
        if len(r) < 2 or not r[1].strip():
            continue
        yr = int(r[1].strip())
        if yr not in BENCHMARK_YEARS:
            continue
        yr_list = []
        for idx_order, (i, addr, side_name) in enumerate(cols):
            val = r[i].strip() if i < len(r) else ""
            dem_info = DEMOLISHED_PLOTS.get(addr)
            if not val:
                if dem_info and yr >= dem_info[0]:
                    sec, sub, occ = "Demolished", dem_info[1], f"Demolished ({dem_info[1]})"
                else:
                    sec, sub, occ = "Blank", "Unrecorded / Not Yet Numbered", "Unrecorded"
            else:
                lines = [l.strip() for l in val.splitlines() if l.strip()]
                p_chunk = "\n".join(lines[:2]) if len(lines) >= 2 else lines[0]
                sec, sub = classify_chunk(p_chunk)
                if sec in ("UNCLASSIFIED", "Unknown", "Vacant", "Rebuilding") and len(lines) > 2:
                    sf, subf = classify_chunk(val)
                    if sf in SECTORS:
                        sec, sub = sf, subf
                if sec == "Demolished" or (dem_info and yr >= dem_info[0] and sec in ("Blank", "Unknown")):
                    sec = "Demolished"
                occ = lines[0] + (f" — {lines[1]}" if len(lines) > 1 else "")
            yr_list.append({
                "a": re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", addr),
                "s": side_name,
                "c": sec,
                "t": sub,
                "o": occ,
                "l": LANDMARKS_AFTER.get(addr, ""),
            })
        snaps[str(yr)] = yr_list
    return snaps


PLATE_DIMS = {
    "01_changing_soul_1844_2026": (1400, 960),
    "02_shrinking_street_and_vacancy": (1400, 900),
    "03_rise_and_extinction_small_multiples": (1400, 1000),
    "04_street_anatomy_strip_map": (1400, 1148),
    "05_centurions_and_stalwarts": (1400, 980),
    "06_churn_giants_and_chambers": (1400, 920),
    "07_two_sides_and_chameleons": (1400, 940),
    "08_independents_vs_chains": (1400, 920),
}


def plate_figure(stem, alt, caption):
    pw, ph = PLATE_DIMS.get(stem, (1400, 940))
    return f"""
    <figure class="report-plate">
      <div class="plate-frame">
        <img src="./infographics/{stem}.svg" alt="{alt}" width="{pw}" height="{ph}">
      </div>
      <figcaption class="plate-actions">
        <span>{caption}</span>
        <span class="dl-links">
          <span class="zoom-hint">Click plate to zoom</span>
          <a href="./infographics/{stem}.svg" download>SVG</a>
          <a href="./infographics/{stem}.png" download>Retina PNG</a>
        </span>
      </figcaption>
    </figure>
    """



def build_door_timelines():
    """Consolidate 1744–2026 occupancy per address into compact [start, end, text, sector] blocks."""
    rows_csv = BASE_DIR / "data" / "classified_plot_years.csv"
    by_addr = {}
    with open(rows_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            addr = re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", r["Address"])
            yr = int(r["Year"])
            sec = r["Macro_Sector_or_State"]
            occ = r["Full_Cell_Text"].strip()
            if sec in ("Blank",):
                continue
            by_addr.setdefault(addr, []).append((yr, occ, sec))

    consolidated = {}
    for addr, entries in by_addr.items():
        entries.sort(key=lambda x: x[0])
        blocks = []
        cur_occ, cur_sec, s_yr, e_yr = None, None, None, None
        for yr, occ, sec in entries:
            if occ == cur_occ and yr == e_yr + 1:
                e_yr = yr
            else:
                if cur_occ is not None:
                    blocks.append([s_yr, e_yr, cur_occ, cur_sec])
                cur_occ, cur_sec, s_yr, e_yr = occ, sec, yr, yr
        if cur_occ is not None:
            blocks.append([s_yr, e_yr, cur_occ, cur_sec])
        consolidated[addr] = list(reversed(blocks))  # Newest first for reading
    return consolidated

def main():
    with open(STATS_PATH, encoding="utf-8") as f:
        stats = json.load(f)

    rich_snaps = extract_rich_snapshots()

    # Preserve natural street walk order (No.1 -> No.33, Nat. Provincial Bank -> No.84)
    street_order = [re.sub(r"\b(Nos?)\.\s+(?=\d)", r"\1.", c["address"]) for c in stats["column_metadata"]]
    doors_data = build_door_timelines()
    ordered_doors = {a: doors_data[a] for a in street_order if a in doors_data}
    for a in doors_data:
        if a not in ordered_doors:
            ordered_doors[a] = doors_data[a]

    payload = {
        "sectors": stats["sectors"],
        "yearly": stats["yearly"],
        "decade_churn": stats["decade_churn"],
        "benchmark_years": BENCHMARK_YEARS,
        "snapshots": rich_snaps,
        "doors": ordered_doors,
    }
    payload_json = json.dumps(payload, separators=(",", ":"))

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>The Changing Soul of Newport High Street (1744–2026) — Newport Cornucopia</title>
  <meta name="description" content="An archival investigation tracing 114 numbered properties and 283 years of recorded trade on Newport High Street (1744–2026) for Newport Cornucopia.">
  <meta property="og:type" content="article">
  <meta property="og:title" content="The Changing Soul of Newport High Street (1744–2026)">
  <meta property="og:description" content="From coaching inns and Victorian drapers to the 1972 Old Green clearance and live music venues: 283 years across 114 doors.">
  <meta property="og:url" content="https://hs.newportcornucopia.co.uk/">
  <meta property="og:image" content="https://hs.newportcornucopia.co.uk/social/card_01_clothes_extinction.png">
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
      scroll-behavior: smooth;
    }}

    body {{
      margin: 0;
      padding: clamp(0.75rem, 2.5vw, 2.25rem);
      font-family: var(--font-body);
      font-size: clamp(1rem, 0.96rem + 0.2vw, 1.1rem);
      line-height: 1.78;
    }}

    .broadsheet {{
      max-inline-size: 76rem;
      margin-inline: auto;
      background-color: var(--paper);
      border: 1px solid var(--rule);
      box-shadow: 0 18px 45px rgba(29, 25, 20, 0.18);
      padding: clamp(1.25rem, 3.5vw, 3.5rem);
      position: relative;
    }}

    .broadsheet::before {{
      content: "";
      position: absolute;
      inset: 0.55rem;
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
      margin-block-end: 1.4rem;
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
    .supplement-teaser {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      background: var(--paper-card);
      border: 1px solid var(--rule);
      border-inline-start: 5px solid var(--accent);
      border-radius: 4px;
      padding: 1rem 1.25rem;
      margin-block: 1.75rem;
    }}
    .supplement-teaser h4 {{
      font-family: var(--font-headline);
      font-size: 1.15rem;
      margin: 0.15rem 0 0.25rem;
      color: var(--ink);
    }}
    .supplement-teaser p {{
      font-family: var(--font-sans);
      font-size: 0.84rem;
      color: var(--ink-muted);
      margin: 0;
    }}
    .supplement-cta {{
      flex: none;
      text-decoration: none;
      font-family: var(--font-sans);
      font-size: 0.82rem;
      font-weight: 800;
      background: var(--accent);
      color: #fff;
      padding: 0.55rem 1rem;
      border-radius: 3px;
    }}
    .supplement-cta:hover {{
      background: #5b150e;
    }}

    /* Masthead */
    .masthead {{
      text-align: center;
      border-block-end: 3px double var(--rule);
      padding-block-end: 1.5rem;
      margin-block-end: 2.25rem;
    }}
    .masthead-brand {{
      font-family: var(--font-masthead);
      font-size: clamp(2.1rem, 4.5vw, 3.4rem);
      color: var(--ink);
      margin: 0;
      line-height: 1.1;
    }}
    .masthead-meta {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 0.5rem;
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--accent);
      border-block: 1px solid var(--rule);
      padding-block: 0.45rem;
      margin-block: 0.75rem 1.35rem;
    }}
    .headline {{
      font-family: var(--font-headline);
      font-size: clamp(1.9rem, 3.8vw, 3.05rem);
      font-weight: 900;
      line-height: 1.14;
      margin: 0.5rem auto;
      max-inline-size: 56rem;
    }}
    .deck {{
      font-family: var(--font-body);
      font-size: clamp(1.02rem, 1.35vw, 1.2rem);
      color: var(--ink-muted);
      max-inline-size: 52rem;
      margin: 0.6rem auto 0;
      font-style: italic;
    }}

    /* Prose Column */
    .prose {{
      max-inline-size: 48rem;
      margin-inline: auto;
    }}
    .prose p {{
      margin-block: 0 1.35rem;
    }}
    .dropcap::first-letter {{
      float: inline-start;
      font-family: var(--font-headline);
      font-size: 3.9rem;
      font-weight: 900;
      line-height: 0.84;
      padding-inline-end: 0.55rem;
      padding-block-start: 0.2rem;
      color: var(--accent);
    }}
    .prose h2 {{
      font-family: var(--font-headline);
      font-size: clamp(1.45rem, 2.3vw, 1.95rem);
      line-height: 1.22;
      color: var(--ink);
      margin-block: 2.6rem 0.85rem;
      padding-block-end: 0.35rem;
      border-block-end: 1px solid var(--rule-light);
      scroll-margin-top: 4.5rem;
    }}

    /* KPI Strip */
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(11.5rem, 1fr));
      gap: 1rem;
      margin-block: 0 2.5rem;
    }}
    .kpi-card {{
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-inline-start: 4px solid var(--accent);
      padding: 0.9rem 1.1rem;
      border-radius: 3px;
    }}
    .kpi-num {{
      font-family: var(--font-headline);
      font-size: 1.95rem;
      font-weight: 800;
      line-height: 1.05;
      color: var(--accent);
    }}
    .kpi-label {{
      font-family: var(--font-sans);
      font-size: 0.82rem;
      font-weight: 700;
      margin-block-start: 0.25rem;
      color: var(--ink);
    }}
    .kpi-sub {{
      font-family: var(--font-sans);
      font-size: 0.74rem;
      color: var(--ink-muted);
    }}

    /* Embedded Report Plates */
    .report-plate {{
      margin: 2.4rem 0;
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      padding: clamp(0.6rem, 1.5vw, 1.1rem);
      border-radius: 4px;
    }}
    .plate-frame {{
      background: var(--paper);
      border: 1px solid var(--rule-light);
      border-radius: 2px;
      overflow: hidden;
    }}
    .plate-frame img {{
      display: block;
      inline-size: 100%;
      block-size: auto;
      cursor: zoom-in;
    }}
    .zoom-hint {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      color: var(--ink-muted);
      margin-inline-end: 0.35rem;
    }}

    /* Native Lightbox Dialog */
    dialog.plate-lightbox {{
      max-inline-size: min(96vw, 88rem);
      max-block-size: 94vh;
      width: 96vw;
      padding: 0;
      border: 2px solid var(--rule);
      border-radius: 5px;
      background: var(--paper-card);
      color: var(--ink);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
      overflow: hidden;
    }}
    dialog.plate-lightbox::backdrop {{
      background: rgba(20, 16, 12, 0.76);
      backdrop-filter: blur(3px);
    }}
    .lightbox-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      padding: 0.65rem 1rem;
      background: var(--paper-dark);
      border-block-end: 1px solid var(--rule-light);
      font-family: var(--font-sans);
      font-size: 0.85rem;
    }}
    .lightbox-close {{
      font-family: var(--font-sans);
      font-weight: 700;
      font-size: 0.8rem;
      background: var(--accent);
      color: #fff;
      border: 0;
      padding: 0.35rem 0.8rem;
      border-radius: 3px;
      cursor: pointer;
    }}
    .lightbox-body {{
      overflow: auto;
      max-block-size: calc(94vh - 3.5rem);
      padding: 0.75rem;
      background: var(--paper);
      text-align: center;
    }}
    .lightbox-body img {{
      max-inline-size: 100%;
      block-size: auto;
      display: block;
      margin-inline: auto;
    }}

    /* Archival Source Coverage Ribbon */
    .source-ribbon {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 0.55rem;
      margin-block: 1.25rem 1.75rem;
    }}
    @media (max-width: 760px) {{
      .source-ribbon {{
        grid-template-columns: repeat(auto-fit, minmax(10.5rem, 1fr));
      }}
    }}
    .source-era {{
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-block-start: 4px solid var(--accent-gold);
      border-radius: 3px;
      padding: 0.6rem 0.65rem;
      font-family: var(--font-sans);
    }}
    .source-era .se-yrs {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 700;
      color: var(--accent);
    }}
    .source-era .se-name {{
      font-size: 0.84rem;
      font-weight: 700;
      color: var(--ink);
      margin-block: 0.15rem;
    }}
    .source-era .se-desc {{
      font-size: 0.74rem;
      line-height: 1.4;
      color: var(--ink-muted);
    }}

    /* Uncertainty badge & cross-link buttons */
    .uncertain-badge {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 0.68rem;
      font-weight: 700;
      background: #efe3c6;
      color: #7c4a0d;
      border: 1px solid #c9a763;
      border-radius: 3px;
      padding: 0.05rem 0.38rem;
      margin-inline-start: 0.4rem;
      vertical-align: middle;
    }}
    .action-pill {{
      font-family: var(--font-sans);
      font-size: 0.76rem;
      font-weight: 700;
      background: var(--paper-card);
      color: var(--accent);
      border: 1px solid var(--accent);
      border-radius: 3px;
      padding: 0.28rem 0.65rem;
      cursor: pointer;
    }}
    .action-pill:hover, .action-pill[aria-pressed="true"] {{
      background: var(--accent);
      color: #fff;
    }}
    .plate-actions {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      padding-block-start: 0.75rem;
      font-family: var(--font-sans);
      font-size: 0.82rem;
      color: var(--ink-muted);
    }}
    .dl-links a {{
      display: inline-block;
      text-decoration: none;
      font-weight: 700;
      font-size: 0.76rem;
      color: var(--accent);
      border: 1px solid var(--accent);
      padding: 0.28rem 0.65rem;
      border-radius: 3px;
      margin-inline-start: 0.35rem;
    }}
    .dl-links a:hover {{
      background: var(--accent);
      color: #fff;
    }}

    /* Vintage Newspaper Clippings & Archival Photo Strips */
    .clipping-strip {{
      margin: 1.75rem 0 2.1rem;
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-block-start: 3px solid var(--accent-gold);
      border-radius: 4px;
      padding: 0.9rem 1rem 1rem;
    }}
    .clipping-kicker {{
      font-family: var(--font-mono);
      font-size: 0.7rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--accent);
      margin-block-end: 0.65rem;
    }}
    .clipping-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 0.9rem;
      align-items: start;
    }}
    @media (max-width: 680px) {{
      .clipping-grid {{
        grid-template-columns: 1fr;
      }}
    }}
    .clipping-card {{
      margin: 0;
      background: var(--paper);
      border: 1px solid var(--rule-light);
      padding: 0.5rem;
      border-radius: 2px;
    }}
    .clipping-card img {{
      display: block;
      inline-size: 100%;
      block-size: auto;
      filter: sepia(0.18) contrast(1.04);
      border: 1px solid rgba(58, 49, 38, 0.22);
      cursor: zoom-in;
    }}
    .clipping-card.is-photo img {{
      filter: none;
    }}
    .clipping-card figcaption {{
      font-family: var(--font-sans);
      font-size: 0.76rem;
      line-height: 1.45;
      color: var(--ink-muted);
      padding-block-start: 0.5rem;
    }}

    /* Interactive Panels */
    .interactive-panel {{
      background: var(--paper-card);
      border: 1px solid var(--rule);
      border-radius: 4px;
      padding: clamp(1rem, 2.5vw, 1.75rem);
      margin-block: 2.5rem;
      scroll-margin-top: 4.5rem;
    }}
    .section-kicker {{
      font-family: var(--font-sans);
      font-size: 0.74rem;
      font-weight: 800;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--accent);
      margin-block-end: 0.2rem;
    }}
    .panel-title {{
      font-family: var(--font-headline);
      font-size: clamp(1.3rem, 2vw, 1.65rem);
      margin: 0 0 0.5rem;
    }}
    .scrubber-header {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      margin-block-end: 0.85rem;
    }}
    .year-readout {{
      font-family: var(--font-headline);
      font-size: 2.3rem;
      font-weight: 900;
      color: var(--accent);
      line-height: 1;
    }}
    .era-badge {{
      font-family: var(--font-sans);
      font-size: 0.78rem;
      font-weight: 700;
      background: var(--paper-dark);
      color: var(--ink);
      padding: 0.28rem 0.68rem;
      border-radius: 3px;
      border: 1px solid var(--rule-light);
    }}
    input[type="range"].year-slider {{
      inline-size: 100%;
      accent-color: var(--accent);
      cursor: pointer;
      height: 1.75rem;
    }}
    .quick-years {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      margin-block: 0.5rem 1.15rem;
    }}
    .quick-btn {{
      font-family: var(--font-mono);
      font-size: 0.75rem;
      font-weight: 600;
      background: var(--paper);
      color: var(--ink);
      border: 1px solid var(--rule-light);
      padding: 0.28rem 0.62rem;
      border-radius: 3px;
      cursor: pointer;
    }}
    .quick-btn:hover, .quick-btn[aria-pressed="true"] {{
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }}
    .bar-rows {{ display: grid; gap: 0.45rem; }}
    .bar-row {{
      display: grid;
      grid-template-columns: minmax(9.5rem, 14rem) 1fr 4.8rem;
      align-items: center;
      gap: 0.75rem;
      font-family: var(--font-sans);
      font-size: 0.82rem;
    }}
    @media (max-width: 560px) {{
      .bar-row {{ grid-template-columns: 1fr 4.2rem; }}
      .bar-track-wrap {{ grid-column: 1 / -1; }}
    }}
    .bar-track-wrap {{
      background: var(--paper-dark);
      height: 1.1rem;
      border-radius: 2px;
      overflow: hidden;
    }}
    .bar-fill {{ height: 100%; transition: width 0.16s ease-out; }}
    .bar-val {{
      font-family: var(--font-mono);
      font-size: 0.78rem;
      text-align: end;
      font-variant-numeric: tabular-nums;
    }}

    /* Door-by-Door Strip Map */
    .pavement-label {{
      font-family: var(--font-sans);
      font-size: 0.8rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-block: 1rem 0.35rem;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}
    .plot-strip {{
      display: flex;
      flex-wrap: wrap;
      gap: 3px;
      padding: 0.6rem;
      background: var(--paper);
      border: 1px solid var(--rule-light);
      border-radius: 3px;
    }}
    .plot-tile {{
      inline-size: 2.15rem;
      block-size: 2.6rem;
      border: 1px solid rgba(29,25,20,0.2);
      border-radius: 2px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: var(--font-mono);
      font-size: 0.65rem;
      font-weight: 700;
      cursor: pointer;
      padding: 0;
      transition: transform 0.1s ease;
    }}
    .plot-tile:hover, .plot-tile:focus-visible {{
      transform: scale(1.18);
      z-index: 3;
      outline: 2px solid var(--ink);
    }}
    .landmark-divider {{
      inline-size: 0.45rem;
      block-size: 2.6rem;
      border-inline-start: 2px dashed var(--accent);
      margin-inline: 2px;
      align-self: center;
    }}
    .inspector-box {{
      margin-block-start: 0.85rem;
      padding: 0.85rem 1.05rem;
      background: var(--paper);
      border: 1px solid var(--rule);
      border-inline-start: 5px solid var(--accent-gold);
      border-radius: 3px;
      min-block-size: 4.4rem;
    }}

    /* Responsive Data Table */
    .table-wrapper {{
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: min(560px, 78vh);
      container-type: inline-size;
      border: 1px solid var(--rule-light);
      background: var(--paper-card);
      margin-block: 2rem;
    }}
    table.heritage-table {{
      inline-size: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-family: var(--font-sans);
      font-size: 0.84rem;
      --label-2: "Avg Active Plots";
      --label-3: "Avg Vacant Plots";
      --label-4: "True Vacancy Rate";
      --label-5: "10-Yr Ground-Floor Survival";
      --label-6: "Era Summary";
    }}
    table.heritage-table caption {{
      text-align: start;
      padding: 0.75rem 1rem;
      font-family: var(--font-headline);
      font-weight: 700;
      font-size: 1.05rem;
      background: var(--paper-dark);
      border-block-end: 1px solid var(--rule-light);
    }}
    table.heritage-table thead {{
      position: sticky;
      inset-block-start: 0;
      z-index: 2;
      background: var(--paper-dark);
    }}
    table.heritage-table th,
    table.heritage-table td {{
      padding: 0.6rem 0.85rem;
      border-block-end: 1px solid var(--rule-light);
      text-align: start;
      font-variant-numeric: tabular-nums;
    }}
    table.heritage-table tbody th {{
      position: sticky;
      inset-inline-start: 0;
      background: var(--paper-card);
      font-family: var(--font-mono);
      font-weight: 700;
      color: var(--accent);
      z-index: 1;
    }}
    @container (width < 600px) {{
      table.heritage-table,
      table.heritage-table thead,
      table.heritage-table tbody,
      table.heritage-table tr,
      table.heritage-table th,
      table.heritage-table td {{ display: block; }}
      table.heritage-table thead {{ display: none; }}
      table.heritage-table tr {{ margin-block-end: 1rem; border: 1px solid var(--rule-light); }}
      table.heritage-table tbody th {{ position: sticky; inset-block-start: 0; background: var(--paper-dark); }}
      table.heritage-table td:nth-child(2)::before {{ content: var(--label-2) ": "; font-weight: 700; }}
      table.heritage-table td:nth-child(3)::before {{ content: var(--label-3) ": "; font-weight: 700; }}
      table.heritage-table td:nth-child(4)::before {{ content: var(--label-4) ": "; font-weight: 700; }}
      table.heritage-table td:nth-child(5)::before {{ content: var(--label-5) ": "; font-weight: 700; }}
      table.heritage-table td:nth-child(6)::before {{ content: var(--label-6) ": "; font-weight: 700; }}
    }}

    /* Sticky Section Jump-Nav */
    .jump-nav {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(245, 239, 225, 0.96);
      backdrop-filter: blur(4px);
      border-block-end: 1px solid var(--rule-light);
      margin-block: -0.5rem 1.75rem;
      padding: 0.45rem 0.25rem;
      display: flex;
      overflow-x: auto;
      gap: 0.35rem;
      font-family: var(--font-sans);
      font-size: 0.76rem;
      font-weight: 700;
    }}
    .jump-nav a {{
      flex: none;
      text-decoration: none;
      color: var(--ink-muted);
      padding: 0.28rem 0.6rem;
      border-radius: 3px;
      border: 1px solid transparent;
    }}
    .jump-nav a:hover {{
      color: var(--accent);
      background: var(--paper-card);
      border-color: var(--rule-light);
    }}

    /* Door & Business Finder */
    .finder-controls {{
      display: grid;
      grid-template-columns: minmax(12rem, 15rem) 1fr;
      gap: 0.75rem;
      margin-block: 0.85rem 1rem;
    }}
    @media (max-width: 640px) {{
      .finder-controls {{ grid-template-columns: 1fr; }}
    }}
    .finder-input, .finder-select {{
      font-family: var(--font-sans);
      font-size: 0.88rem;
      padding: 0.55rem 0.75rem;
      border: 1px solid var(--rule);
      border-radius: 3px;
      background: var(--paper);
      color: var(--ink);
      inline-size: 100%;
    }}
    .finder-select {{
      appearance: none;
      -webkit-appearance: none;
      padding-inline-end: 2.2rem;
      background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath fill='none' stroke='%233a3126' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round' d='M1 1.5L6 6.5L11 1.5'/%3E%3C/svg%3E");
      background-repeat: no-repeat;
      background-position: right 0.75rem center;
      cursor: pointer;
    }}
    .timeline-list {{
      max-block-size: 24rem;
      overflow-y: auto;
      display: grid;
      gap: 0.45rem;
      padding-inline-end: 0.25rem;
    }}
    .timeline-item {{
      display: grid;
      grid-template-columns: 7.5rem 1fr;
      gap: 0.75rem;
      padding: 0.55rem 0.75rem;
      background: var(--paper);
      border: 1px solid var(--rule-light);
      border-inline-start: 4px solid var(--accent-gold);
      border-radius: 2px;
      font-size: 0.86rem;
    }}
    @media (max-width: 520px) {{
      .timeline-item {{ grid-template-columns: 1fr; gap: 0.2rem; }}
    }}
    .tl-years {{
      font-family: var(--font-mono);
      font-size: 0.78rem;
      font-weight: 700;
      color: var(--accent);
    }}

    /* Year You Were Born Memory Card */
    .memory-controls {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.65rem;
      margin-block: 0.75rem 1.05rem;
    }}
    .memory-input-group {{
      display: inline-flex;
      align-items: stretch;
      border: 1.5px solid var(--accent);
      border-radius: 4px;
      overflow: hidden;
      background: var(--paper);
    }}
    .memory-year-input {{
      font-family: var(--font-mono);
      font-size: 1.05rem;
      font-weight: 700;
      width: 6.5rem;
      padding: 0.48rem 0.6rem;
      border: 0;
      background: var(--paper);
      color: var(--ink);
      text-align: center;
    }}
    .memory-year-input:focus {{
      outline: none;
      background: #fff;
    }}
    .memory-submit-btn {{
      font-family: var(--font-sans);
      font-size: 0.85rem;
      font-weight: 800;
      background: var(--accent);
      color: #fff;
      border: 0;
      padding: 0.5rem 1.05rem;
      cursor: pointer;
    }}
    .memory-submit-btn:hover {{
      background: #5b150e;
    }}
    .mc-subtle-btn {{
      font-family: var(--font-sans);
      font-size: 0.72rem;
      font-weight: 700;
      background: transparent;
      color: var(--ink-muted);
      border: 1px solid var(--rule-light);
      border-radius: 3px;
      padding: 0.18rem 0.5rem;
      cursor: pointer;
    }}
    .mc-subtle-btn:hover {{
      color: var(--accent);
      border-color: var(--accent);
      background: var(--paper);
    }}
    .memory-card-preview {{
      background: var(--paper);
      border: 2px solid var(--rule);
      border-radius: 4px;
      padding: 1.15rem 1.25rem;
      position: relative;
      box-shadow: inset 0 0 0 4px var(--paper), inset 0 0 0 5px var(--rule-light);
    }}
    .mc-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 0.5rem;
      border-block-end: 1px solid var(--rule-light);
      padding-block-end: 0.55rem;
      margin-block-end: 0.8rem;
    }}
    .mc-title {{
      font-family: var(--font-headline);
      font-size: 1.45rem;
      font-weight: 900;
      color: var(--ink);
      margin: 0;
    }}
    .mc-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
      gap: 0.85rem;
      font-family: var(--font-sans);
      font-size: 0.84rem;
    }}
    .mc-box {{
      background: var(--paper-card);
      border: 1px solid var(--rule-light);
      border-radius: 3px;
      padding: 0.7rem 0.85rem;
    }}
    .mc-box h4 {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
      margin: 0 0 0.4rem;
    }}
    .mc-shops {{
      list-style: none;
      padding: 0;
      margin: 0;
      display: grid;
      gap: 0.3rem;
    }}
    .mc-shops li {{
      display: flex;
      gap: 0.45rem;
      align-items: baseline;
    }}
    .mc-door {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 700;
      color: var(--accent);
      min-inline-size: 3.1rem;
    }}

    .mc-cta-bar {{
      margin-block-start: 0.9rem;
      padding: 0.85rem 1rem;
      background: var(--paper-dark);
      border: 1px solid var(--rule);
      border-inline-start: 5px solid var(--accent);
      border-radius: 3px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
    }}
    .mc-cta-btn {{
      display: inline-block;
      text-decoration: none;
      font-family: var(--font-sans);
      font-size: 0.92rem;
      font-weight: 800;
      background: var(--accent);
      color: #fff;
      padding: 0.65rem 1.25rem;
      border-radius: 4px;
      box-shadow: 0 4px 12px rgba(124, 31, 22, 0.28);
      letter-spacing: 0.01em;
    }}
    .mc-cta-btn:hover {{
      background: #5b150e;
      transform: translateY(-1px);
    }}

    /* Back to Top Square Button */
    .back-to-top {{
      position: fixed;
      right: 1.4rem;
      bottom: 1.4rem;
      z-index: 40;
      width: 2.75rem;
      height: 2.75rem;
      display: flex;
      align-items: center;
      justify-content: center;
      background: var(--paper-card);
      color: var(--accent);
      border: 1.5px solid var(--rule);
      border-radius: 4px;
      box-shadow: 0 6px 18px rgba(29, 25, 20, 0.22);
      cursor: pointer;
      opacity: 0;
      pointer-events: none;
      transform: translateY(8px);
      transition: opacity 0.2s ease, transform 0.2s ease, background 0.15s ease, color 0.15s ease;
    }}
    .back-to-top.is-visible {{
      opacity: 1;
      pointer-events: auto;
      transform: translateY(0);
    }}
    .back-to-top:hover {{
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }}

    /* Print / Save-as-PDF Broadsheet Rules */
    @media print {{
      html, body {{ background: #fff !important; padding: 0 !important; }}
      .broadsheet {{ box-shadow: none !important; border: 0 !important; padding: 0 !important; max-inline-size: 100% !important; }}
      .broadsheet::before, .edition-bar, .supplement-teaser, .jump-nav, .interactive-panel, .dl-links, .back-to-top {{ display: none !important; }}
      .report-plate, h2 {{ break-inside: avoid; page-break-inside: avoid; }}
      a {{ color: inherit !important; text-decoration: none !important; }}
    }}
  </style>
</head>
<body>
  <article class="broadsheet">
    <nav class="edition-bar" aria-label="Newport Cornucopia Special Edition">
      <div class="edition-tabs">
        <span class="edition-label">Special Edition:</span>
        <a class="edition-tab is-active" href="./index.html" aria-current="page">Main Broadsheet Report</a>
        <a class="edition-tab" href="./tapestry.html">Supplement I · Tapestry</a>
        <a class="edition-tab" href="./flows.html">Supplement II · Trade Reincarnation</a>
        <a class="edition-tab" href="./walk.html">Supplement III · Street Walk</a>
      </div>
    </nav>

    <header class="masthead">
      <p class="masthead-brand">Newport Cornucopia</p>
      <div class="masthead-meta">
        <span>Special Archival Report</span>
        <span>1744 – 2026 · 283 Years · 114 Numbered Properties</span>
        <span>Newport, Monmouthshire</span>
      </div>
      <h1 class="headline">The Changing Soul of Newport High Street (1744–2026)</h1>
      <p class="deck">A look back at the changing shops, pubs, and businesses of Newport’s oldest street across 114 numbered properties and 283 years of recorded trade (1744–2026).</p>
    </header>

    <nav class="jump-nav" aria-label="Article sections">
      <a href="#sec-prologue">1744–1843 Prologue</a>
      <a href="#sec-victorian">Victorian Emporium</a>
      <a href="#sec-edwardian">Edwardian Peak</a>
      <a href="#sec-bulldozer">1972 Bulldozer</a>
      <a href="#sec-modern">1980–2026 Pub &amp; Music Street</a>
      <a href="#sec-two-sides">East vs. West</a>
      <a href="#sec-ownership">Independents vs. Chains</a>
      <a href="#sec-finder">Door &amp; Business Finder</a>
      <a href="#sec-research">Research Notes</a>
    </nav>

    <section class="kpi-grid" aria-label="Headline archival statistics">
      <div class="kpi-card">
        <div class="kpi-num">114 Plots</div>
        <div class="kpi-label">Numbered Properties</div>
        <div class="kpi-sub">Across 283 years (1744–2026)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num">93 Shops</div>
        <div class="kpi-label">Edwardian Peak (1906–08)</div>
        <div class="kpi-sub">Vs. 41 active frontages in 2026</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num">41% → 0%</div>
        <div class="kpi-label">Apparel &amp; Footwear</div>
        <div class="kpi-sub">33 shops in 1938 · Zero since 2018</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num">32 Plots</div>
        <div class="kpi-label">Lost to Clearances</div>
        <div class="kpi-sub">21 erased in 1971–72 Old Green</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-num">56.1%</div>
        <div class="kpi-label">Hospitality &amp; Dining Today</div>
        <div class="kpi-sub">Pubs, music venues, cafes &amp; food</div>
      </div>
    </section>

    <div class="prose">
      <p class="dropcap">For nearly three centuries, High Street has been the commercial heart of Newport. Long before Commercial Street stretched south toward the docks or modern shopping centres pulled shoppers elsewhere, High Street was the narrow gateway through which almost every traveller, drover, mail coach, and merchant entered Monmouthshire’s growing port town from Newport Bridge. Following every numbered doorway along its East and West sides from the mid-eighteenth century to 2026 is like watching the story of British high streets play out in miniature on one Welsh street.</p>

      <p>By tracking who occupied each of the 114 numbered properties year by year—walking south down the left-hand East side from <code>No.1</code> by Newport Bridge to <code>No.33</code> toward Westgate, and back north up the West side from the <code>NatWest Bank</code> corner and <code>No.34</code> at Bridge Street to <code>No.84</code> beyond Shaftesbury Street—more than a thousand different ground-floor business names emerge across 283 years. Counting ground-floor shops only, the records show a street that grew to an Edwardian peak of ninety-three shops open at the same time in 1906–1908, dressed generations of Newportonians during an interwar menswear boom when over two-fifths of the street sold clothes or shoes, lost nearly a third of its historic buildings to twentieth-century road clearances, and eventually reinvented itself after the last clothes shop closed. Today, more than fifty-six per cent of occupied ground-floor units on High Street are pubs, live music venues, cafes, or restaurants—a huge change from a century ago, when the street was overwhelmingly a place to buy clothes, boots, and groceries.</p>
    </div>

    {plate_figure("01_changing_soul_1844_2026", "Plate I: The Changing Soul of Newport High Street (1744–2026)", "<strong>Plate I:</strong> Ground-floor trade sector composition (1844–2026) with the 1744–1843 coaching-inn prologue.")}

    <!-- Interactive Scrubber -->
    <section class="interactive-panel" aria-labelledby="scrubber-heading">
      <div class="section-kicker">Interactive Companion · Ground-Floor Trade Mix</div>
      <h3 id="scrubber-heading" class="panel-title">Inspect High Street Year-by-Year (1844–2026)</h3>
      <div class="scrubber-header">
        <div style="display:flex; flex-wrap:wrap; align-items:center; gap:0.65rem;">
          <span id="yr-display" class="year-readout">1910</span>
          <span id="yr-era" class="era-badge">Edwardian Peak</span>
          <button id="play-timelapse" type="button" class="action-pill" aria-pressed="false">▶ Play 1844–2026</button>
        </div>
        <div id="yr-meta" style="font-family:var(--font-mono); font-size:0.82rem; color:var(--ink-muted);"></div>
      </div>
      <input id="yr-slider" class="year-slider" type="range" min="1844" max="2026" value="1910" aria-label="Select year from 1844 to 2026">
      <div class="quick-years" id="quick-years-bar"></div>
      <div class="bar-rows" id="sector-bars"></div>
    </section>

    <div class="prose">
      <h2 id="sec-prologue">Coaching Inns, River Craft, and Chartist Footsteps (1744–1843)</h2>
      <p>During the century before regular town directories and systematic street numbering took hold, High Street enters the historical record mostly through its great coaching and posting inns, alongside well-known townspeople such as surgeons and prominent shop owners. That early prominence does not mean Georgian High Street lacked everyday shops—rather, coaching inns, posting houses, pubs, and leading tradespeople were the ones most likely to advertise in early regional newspapers or be named as venues for auctions, public meetings, and stagecoach departures. The earliest anchor point uncovered so far in this ongoing research appears in 1744 at <code>No.1</code>, immediately beside the river crossing, where William Morgan kept the <em>Heathcock Inn</em>. Under a succession of landlords—William Hughes in the 1760s, William Davis in the 1780s, Henry Jones in the 1820s, and John and Sarah Church in the 1840s—the <em>Heathcock</em> greeted arrivals off the bridge for 106 years before evolving into the <em>Bridge Hotel</em> in 1850 and finally falling to bridge-approach widening in 1894. Nine years after the <em>Heathcock</em> first appears, the <em>King’s Head Inn</em> enters the record in 1753 at <code>Nos.7</code> and <code>7-8</code>. Outlasting every other commercial name on the street, the <em>King’s Head</em> logged an astonishing 260 active years before closing as a hotel after 2012 and becoming <em>King’s Court Apartments</em> in 2016. Just across Carpenter’s Arms Lane at <code>No.9</code>, Richard Hopkins was keeping the <em>Carpenters Arms</em> by 1785—an inn that had also hosted council meetings in the mid-eighteenth century; though wine merchants <em>John Dobell &amp; Co.</em> held the primary directory listing at <code>No.9</code> between 1873 and 1952 (with a shop at the front and the pub set further back in the building in later years), a public house still trades there as <em>Carpenters</em> in 2026, spanning 242 years of Newport history.</p>

      <p>Around these early inns, early nineteenth-century records offer tentative flashes of a working river port—including a single 1801 entry under <code>No.37</code> noting <em>“John Wells? Carpenter and Boat Builder”</em>, a reminder of how closely the yards behind the West side communicated with the Usk quays and Pillgwenlly wharves. Two decades later, the opening of the <em>Masonic Hall</em> at <code>No.15</code> in 1821 and the publication of <em>Pigot’s Directory</em> in 1822 bring Georgian High Street into sharper focus. Wine merchant David Harrhy, ironmonger Thomas Hawkins at <code>No.45</code>, saddler and harness maker J. Llewelyn Brown at <code>No.46</code>, grocer Peter Napper at <code>No.65</code>, surgeon and county coroner William Brewer at <code>No.66</code>, and bootmaker Morris Morris at <code>No.73</code> already formed the spine of a self-contained market town. Most evocative of all are tentative entries in 1822 and 1830 placing <em>John Frost</em> around <code>Nos.52–53</code>. Long before he marched down Stow Hill at the head of the Chartists toward the Westgate Hotel in November 1839, Newport’s famous draper and reformist mayor was rooted in the daily commercial life of High Street.</p>

      <aside class="clipping-strip" aria-label="18th- and early 19th-century High Street inn newspaper notices">
        <div class="clipping-kicker">From the Early Press · Three Great Inns of High Street (1771–1812)</div>
        <div class="clipping-grid">
          <figure class="clipping-card">
            <img src="./media/adverts/heathcock_1771_stray_cow.jpg" alt="1771 newspaper notice placed by William Davis of the Heath Cock, Newport, regarding a stray cow" loading="lazy">
            <figcaption><strong>September 1771 · The Heath Cock (No.1):</strong> Landlord <em>William Davis</em> gives nine final days to claim a cow that had strayed in June. Under old estray law, a stray animal had to be proclaimed (“cried”) by town criers in three different market towns—and formally kept for a year and a day to give the owner time to claim it—before it could legally be sold to cover its feed and stabling.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/heathcock_auction_hay.jpg" alt="18th-century auction notice at the Sign of the Heath-Cock, near the Bridge in Newport, for 120 tons of hay handy for shipping" loading="lazy">
            <figcaption><strong>Auction “at the Sign of the Heath-Cock, near the Bridge”:</strong> An auction of 120 tons of hay “very handy for shipping”—showing both why coaching inns appear so often in early newspapers and how closely High Street tied into the River Usk trade.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/kings_head_1812_auction.jpg" alt="1812 auction notice at the King's Head Inn, Newport, for Marshfield estates" loading="lazy">
            <figcaption><strong>c. 1812 · King’s Head Inn (Nos.7–8):</strong> A Marshfield estate auction naming <em>Sir Charles Morgan</em> (Tredegar House), the daily <em>London to Milford</em> mail road, and young Newport solicitor <em>Mr. Prothero, Jun.</em>—later coal magnate Thomas Prothero, famous rival of Chartist leader John Frost.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/carpenters_arms_1806_auction.jpg" alt="1806 auction notice at the Carpenter's Arms, Newport, for ash plantation and coppice wood at St. Julian's Wood" loading="lazy">
            <figcaption><strong>November 1806 · Carpenter’s Arms (No.9):</strong> Auction of ash and coppice woodland at <em>St. Julian’s Wood</em> near Caerleon, noting the weekly “Market Boat” trading down the River Usk from Caerleon to Bristol.</figcaption>
          </figure>
        </div>
      </aside>

      <h2 id="sec-victorian">The Self-Sufficient Victorian Emporium (1844–1889)</h2>
      <p>By 1844, propelled by the opening of Newport’s Town Dock in 1842 and surging Monmouthshire coal exports, street-wide directory coverage leaps to fifty-seven active ground-floor shops—with not a single vacant frontage recorded. What distinguishes mid-Victorian High Street from any modern shopping street is that it did not merely retail goods manufactured elsewhere; it actively fashioned, cured, stitched, and blended what it sold on the premises. In 1845, four-fifths of the street was dedicated to feeding, clothing, shoeing, or equipping the town and its horse-drawn hinterland.</p>

      <p>A pedestrian strolling High Street in the late 1840s passed currier and tanner William Rees at <code>No.40</code> (succeeded there by tanner W.H. Parsons until 1884), saddlers J. Llewelyn Brown and Edward Daniel, and coachbuilder Lazarus Roberts at <code>No.51</code>. Grocers such as John Morgan at <code>No.36</code> and William Compton at <code>No.57</code> doubled as tallow chandlers, rendering candles behind their provision counters, while Benjamin Jeffreys sold hardware under the emblem of <em>“The Golden Key”</em> at <code>No.18</code> and blacksmiths Hawkins &amp; Webb worked iron at <code>No.45</code>. At <code>No.39</code>, Mary Loder plaited straw bonnets for nearly twenty years, while cabinet makers David Jones (<code>No.26</code>) and Moss &amp; Newman (<code>No.52</code>) furnished growing Victorian parlours.</p>

      <aside class="clipping-strip" aria-label="Victorian trade directory display adverts">
        <div class="clipping-kicker">From the Victorian Trade Directories · 1848 &amp; 1877</div>
        <figure class="clipping-card" style="margin-block-end:0.9rem;">
          <img src="./media/adverts/george_michael_1877_no51.jpg" alt="1877 Johns's Directory illustrated advert for George Michael, Saddlery and Harness manufacturer, 51 High Street, Newport" loading="lazy">
          <figcaption><strong>1877 (John’s Directory) · George Michael, Saddlery &amp; Harness (No.51):</strong> Featuring a classic engraving of saddle, collar, whip, and spur—and proud proof that goods were “manufactured on the premises by First-Class Workmen,” from leather hose and valves to waterproof coats and bonnet boxes.</figcaption>
        </figure>
        <div class="clipping-grid">
          <figure class="clipping-card">
            <img src="./media/adverts/wm_hopkins_1848_no50.jpg" alt="1848 Kelly's Directory advert for Wm. Hopkins, Hair Dresser and Fancy Repository, 50 High Street, Newport" loading="lazy">
            <figcaption><strong>1848 (Kelly’s Directory) · Wm. Hopkins (No.50):</strong> A quintessential Victorian “fancy repository” combining hairdressing, English and foreign perfumery, cigars, meerschaum pipes, tortoiseshell combs, and dressing cases under one roof.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/r_burke_1848_no29.jpg" alt="1848 Kelly's Directory advert for R. Burke, Hatter, 29 High Street, Newport" loading="lazy">
            <figcaption><strong>1848 (Kelly’s Directory) · R. Burke, Hatter (No.29):</strong> Military, navy, and travelling caps alongside “men’s strong working caps of every description,” japanned felt hats, and bowlers.</figcaption>
          </figure>
        </div>
      </aside>

      <p>Because the archive draws from contemporary newspaper notices as well as directories, it also preserves vivid curiosities of nineteenth-century street life. In 1847, <code>No.56</code> enters the record purely via an advertisement for a <em>“Pointer Dog For Sale”</em>. A year later, bootmaker John Whitchurch at <code>No.16</code> was sharing premises with <em>Signor Morosini, Portrait Painter (Milan)</em>, while <code>No.11</code> briefly housed <em>J.J. Evans &amp; Co.’s India Rubber and Gutta Percha Depot</em> in 1851 before Cornelius Evans turned it into a musical-instrument shop. By 1856, early photographic pioneers Villiers &amp; Andrews had established studios alongside silversmith Nugent Wells at <code>No.59</code>.</p>

      <p>Because nineteenth-century directories listed businesses under personal names rather than trading brands, the Victorian and Edwardian entries also preserve the names of many women who ran shops, inns, and dining rooms on High Street. At <code>No.55</code>, <em>Mrs M.S. Holmes</em> conducted a millinery business for twenty years (1841–1860) before handing the shopfront to <em>Mrs Tadd</em> for a further thirty years (1861–1890), creating half a century of unbroken trade at a single doorway. Around the corner at <code>No.35</code>, <em>Mrs Morgan Evans</em> ran one of Newport’s premier bookselling, printing, and stationery houses for nearly three decades (1838–1867), while <em>Mary Loder</em> made straw bonnets at <code>No.39</code> (1844–1860) and <em>Miss Emily Horne</em> and <em>Mrs Williams</em> operated a <em>Berlin Wool Repository</em> and <em>Mudie’s Branch Library</em> at <code>No.63</code> in the 1860s. Women also appear prominently among the street’s hoteliers and caterers: <em>Sarah Church</em> and <em>Anne Allen</em> presided over the <em>Heathcock</em> and <em>Bridge Hotel</em> at <code>No.1</code>, <em>Mrs R. Price</em> kept <em>The Greyhound</em> at <code>No.49</code> (1886–1895), <em>Mrs Margaret Sadler</em> and <em>Mrs Mary M. Woodcock</em> managed the <em>Old Ship</em> at <code>No.21</code>, <em>Mrs M.A. Rosser</em> ran a confectionery shop at <code>No.10a</code>, and a succession of women proprietors—<em>Mrs E. Gastrell</em>, <em>Mrs M. Llewellin</em>, <em>Mrs S. James</em>, and <em>Mrs F. Peters</em>—kept the <em>Bristol Dining Rooms</em> at <code>No.4</code> running through the early twentieth century alongside florist <em>Miss A.M. Harding</em> at <em>The Rosery</em> (<code>No.22b</code>).</p>

      <p>As Newport’s docklands boomed through the 1870s and 1880s, the number of open shops climbed steadily from sixty to seventy-nine, while empty ground-floor units averaged barely 0.1 per cent across the entire 1880s. Banks began claiming prominent stone corners—most memorably at the southern end of the West side, where the <em>Provincial Banking Corporation</em> opened in 1865 before moving to Cardiff in 1870, when the <em>National Provincial Bank of England</em> moved straight into the premises, beginning a banking presence that still trades on the exact same corner as <em>NatWest</em> 162 years later. Over the same decades, the Victorian temperance movement opened alcohol-free rivals directly opposite the street’s coaching inns, led by C. Lee’s <em>Great Western Coffee Tavern</em> at <code>No.64</code> (1882) and Harry Davies’s <em>Shaftesbury Temperance Hotel</em> and restaurant at <code>Nos.72–73</code> (1894).</p>

      <aside class="clipping-strip" aria-label="Victorian High Street newspaper adverts">
        <div class="clipping-kicker">From the Victorian Press · Makers, Milliners, Photographers &amp; Curiosities</div>
        <div class="clipping-grid">
          <figure class="clipping-card">
            <img src="./media/adverts/parsons_currier_no40.jpg" alt="Newspaper advert for W.H. Parsons, late William Rees, Currier and Leather Seller, 40 High Street, Newport" loading="lazy">
            <figcaption><strong>W.H. Parsons, Currier &amp; Leather Seller (No.40):</strong> Taking over the business run for fifteen years by <em>William Rees</em>, supplying boot and shoe makers with Morocco and patent leathers, hemp, flax, and gutta percha.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/mrs_tadd_1880_no55.jpg" alt="October 1880 newspaper advert for Mrs Tadd's Millinery at 55 High Street, Newport" loading="lazy">
            <figcaption><strong>October 1880 · Mrs Tadd, Millinery (No.55):</strong> Inviting “the Ladies of Newport and the Neighbourhood” to inspect her winter season show of millinery—part of fifty unbroken years of trade at <code>No.55</code> following <em>Mrs M.S. Holmes</em>.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/villiers_andrews_photo.jpg" alt="Closing notice for Villiers & Andrews, Photograph Portraits from One Shilling, Old Canal Office, High Street, Newport" loading="lazy">
            <figcaption><strong>Villiers &amp; Andrews (Old Canal Office, High Street):</strong> Early photographic pioneers announcing that “the only Establishment in Newport where a First Class Photograph Portrait can be obtained” would shortly close—portraits from one shilling.</figcaption>
          </figure>
          <figure class="clipping-card">
            <img src="./media/adverts/pointer_dog_1847.jpg" alt="1847 newspaper advert for a liver-coloured and white pointer dog for sale on High Street, Newport" loading="lazy">
            <figcaption><strong>1847 · “Pointer For Sale” (No.56):</strong> A classic slice of everyday nineteenth-century street life—a “liver-coloured and white pointer dog, a first-rate hunter, and perfectly staunch” offered for sale at <code>No.56</code> High Street.</figcaption>
          </figure>
        </div>
      </aside>
    </div>

    {plate_figure("03_rise_and_extinction_small_multiples", "Plate III: The Rise & Extinction of Everyday High Street Trades", "<strong>Plate III:</strong> Twelve bellwether ground-floor trades tracked across 182 years, from horse-drawn leather crafts to modern hospitality.")}

    <div class="prose">
      <h2 id="sec-edwardian">Edwardian Peak, Chain Tailors, and Glimpses Overhead (1890–1939)</h2>
      <p>Between 1890 and the outbreak of the First World War, High Street reached the absolute peak of its commercial density. Street-widening works in 1891–93, the bustle of <em>Market Arcade</em> and <em>Newport Arcade</em>, and the addition of new numbered buildings at the northern end in 1894–95—extending the West side to <code>No.77</code> by the castle and wrapping <code>Nos.78–84</code> across to meet the existing <code>No.1</code> rather than renumbering the rest of the street—lifted active ground-floor occupancy to ninety-three shops in 1906–1908, holding above ninety right through the 1910s and 1920s.</p>

      <p>Modern mass retail, media, and entertainment crystallised on High Street during these decades. In 1897, the <em>South Wales Argus</em> moved into <code>No.14</code> (expanding across <code>No.15</code> in 1923), anchoring Newport journalism on the street for the next seventy-two years opposite offices of the <em>Western Mail</em> and the <em>Monmouthshire Evening Post</em>. In 1908, tucked inside <em>Greenland &amp; Co.’s</em> famous <em>“Noah’s Ark Corridor”</em> at <code>No.50</code>, <em>Marks and Spencer</em> operated an early <em>1d Bazaar</em>, while in 1911 <code>No.56</code> flickered to life as the <em>Newport Electric Theatre</em>—renamed the <em>Rialto Cinema</em> in 1920.</p>

      <p>Although this archival project focused primarily on ground-floor shopfronts—meaning upper-floor offices were noted only incidentally when they caught the eye in directory listings or newspaper advertisements, and cannot be used to judge whether upper floors house fewer or more tenants today—those incidental glimpses reveal an evocative layer of named <em>Chambers</em> overhead. Across various years, directory entries refer to <em>Emlyn Chambers</em> (<code>No.38a</code>), <em>Mercantile</em> and <em>High Street Chambers</em> (<code>Nos.51–52</code>), <em>Griffin</em> and <em>Kelvin Chambers</em> (<code>No.27</code>), <em>Winchester Chambers</em> (<code>No.28</code>), <em>Pembroke Chambers</em> (<code>No.30</code>), <em>Queen’s Chambers</em> (<code>No.41</code>), <em>King’s Chambers</em> (<code>No.67</code>), <em>Imperial Chambers</em> (<code>No.70</code>), <em>Shaftesbury Chambers</em> (<code>No.74</code>), <em>Castle Chambers</em> (<code>No.84</code>), and <em>Prince’s Chambers</em> by Station Approach. Within those stairwells worked coal exporters, colliery proprietors, solicitors such as <em>Davis, Lloyd &amp; Wilson</em>, architects <em>Fawckner, Habershon &amp; Co.</em>, dentists, trade unions, and tax inspectors—an intricate professional world operating directly above the drapers and tea rooms below.</p>

      <aside class="clipping-strip" aria-label="Edwardian and early 20th-century High Street photographs">
        <div class="clipping-kicker">From the Photo Archive · Edwardian &amp; Interwar High Street</div>
        <div class="clipping-grid">
          <figure class="clipping-card is-photo">
            <img src="./media/photos/hodges_clothiers_edwardian.jpg" alt="Hand-tinted Edwardian postcard of High Street Newport showing Hodges & Sons Clothiers and a double-decker tram" loading="lazy">
            <figcaption><strong>Hodges &amp; Sons, Clothiers (Nos.29–30):</strong> A hand-tinted postcard from High Street’s Edwardian heyday, with tram No.34 rolling past <em>Hodges &amp; Sons</em> and <em>Cash &amp; Co.</em>—the heart of the street’s clothing and footwear row.</figcaption>
          </figure>
          <figure class="clipping-card is-photo">
            <img src="./media/photos/rialto_cinema_no56.jpg" alt="Photograph of the Newport Rialto Cinema at No.56 High Street next to No.55" loading="lazy">
            <figcaption><strong>Rialto Cinema (No.56) &amp; No.55:</strong> Formerly the 1911 <em>Newport Electric Theatre</em>, renamed the <em>Rialto</em> in 1920—standing right beside the raised <code>55</code> façade where <em>Mrs Tadd</em> once traded.</figcaption>
          </figure>
        </div>
      </aside>
    </div>

    {plate_figure("06_churn_giants_and_chambers", "Plate VI: Chains, Commercial Churn & Glimpses Above the Shops", "<strong>Plate VI:</strong> Ground-floor ten-year business stability, multi-plot consolidation, and qualitative examples of named upper-floor Chambers.")}

    <aside class="supplement-teaser" aria-label="Interactive Supplement III">
      <div>
        <div class="section-kicker" style="margin:0;">Special Supplement III · Architectural Street Elevation</div>
        <h4>Walk Down High Street in Any Year (1844–2026)</h4>
        <p>Stroll past stylised East &amp; West shopfronts — watch multi-plot giants like <em>Montague Burton</em>, <em>British Home Stores</em>, and <em>The Corn Exchange</em> merge neighbouring doorways, and see the 1972 clearance turn the north end into ghost outlines.</p>
      </div>
      <a class="supplement-cta" href="./walk.html">Open Street Walk →</a>
    </aside>

    <div class="prose">
      <p>At street level, the interwar years belonged overwhelmingly to clothing and footwear. As everyday butchery and greengrocery concentrated inside Newport Market or followed tram and bus routes into expanding residential suburbs, regional and national clothing multiples competed fiercely for High Street window space. By 1938, thirty-three of High Street’s eighty active plots—41.3 per cent of the entire street—were occupied by tailors, drapers, milliners, hatters, or shoe shops. <em>Montague Burton</em> simultaneously operated two multi-plot tailoring palaces—one built on the demolished <em>Old Ship Inn</em> site at <code>Nos.20–21</code> in 1929, and a second spanning <code>Nos.31–33</code> from 1935—alongside <em>The Fifty Shilling Tailors</em> (<code>No.19</code>), <em>Alexandre</em> (<code>No.24</code>), <em>Hodges &amp; Sons</em> (<code>Nos.29–30</code>), <em>Weaver to Wearer</em> (<code>Nos.38–38a</code>), local stalwart <em>Masters &amp; Co. (“The Newport Clothiers”, <code>Nos.39–40</code>)</em>, <em>Baker &amp; Manhire</em> (<code>No.40a</code>), <em>E.G. Taylor &amp; Sons</em> (<code>No.43</code>), <em>Kimptons</em> (<code>No.44</code>), <em>G.A. Dunn &amp; Co.</em> (<code>No.48</code>), and footwear rivals <em>W. Evans &amp; Co.</em>, <em>George Oliver</em>, <em>Stead &amp; Simpson</em>, and <em>Trueform</em>. Multi-plot businesses, which had accounted for barely four per cent of frontages in 1850, occupied forty per cent of active plots by 1938. Over the same decade, however, municipal road planners took their first major bite out of the street’s fabric, demolishing <code>Nos.71–77</code> in 1935–36 to widen Shaftesbury Street.</p>

      <h2 id="sec-bulldozer">Wartime Freeze, Mid-Century Modernity, and the 1972 Bulldozer (1940–1979)</h2>
      <p>The Second World War locked High Street’s commercial roster in place: fully 85.0 per cent of ground-floor businesses trading in 1940 survived to the end of the decade, the highest ten-year stability rate in the street’s history. Vacant units were pressed into home-front service, most memorably in 1941 when <em>Cadbury’s Food Hints Shop</em> opened at <code>No.50</code> to stage wartime cookery demonstrations, followed by recruiting offices for the Monmouthshire Regiment, the Army, WRAC, and the RAF, and the <em>Newport War Saving Centre</em> in 1946. As peace returned in 1945, <em>British Home Stores</em> took over <code>Nos.25–26</code>, joining <em>W.H. Smith &amp; Son</em> (<code>Nos.35–35a</code>, which had replaced <em>Cordey’s Supply Stores</em> in 1922) at the heart of post-war shopping trips.</p>

      <p>Throughout the 1950s and 1960s, High Street remained prosperous and virtually full, averaging seventy-nine active plots and barely one per cent vacancy. Pre-war milk bars at <code>No.23a</code> (<em>Farmer Giles</em> and <em>Fortsnacks</em>) gave way in 1960 to Newport’s <em>Wimpy Bar</em>, while wireless, television, and record shops—<em>Max Stone</em>, <em>Rediffusion</em>, <em>Boyds of Bond Street</em>, <em>Godfrey &amp; Co.</em>, and later <em>Spillers Records</em>—reflected rising household affluence. Even in 1968, when <em>C&amp;A Modes</em> arrived alongside <em>British Home Stores</em> and <em>Watches of Switzerland</em>, few shoppers would have guessed how abruptly the northern streetscape was about to end.</p>

      <aside class="clipping-strip" aria-label="Mid-century High Street photographs">
        <div class="clipping-kicker">From the Photo Archive · Mid-Century Multiples &amp; Press Row</div>
        <div class="clipping-grid">
          <figure class="clipping-card is-photo">
            <img src="./media/photos/bhs_alexandre_highst.jpg" alt="Photograph of British Home Stores and Alexandre Tailors on Newport High Street" loading="lazy">
            <figcaption><strong>British Home Stores &amp; Alexandre Tailors (Nos.24–26):</strong> Post-war High Street at full bustle, with national variety stores and chain tailors filling multi-plot frontages beside <em>Crown Arcade</em>.</figcaption>
          </figure>
          <figure class="clipping-card is-photo">
            <img src="./media/photos/south_wales_argus_vans.jpg" alt="Fleet of South Wales Argus delivery vans lined up outside Evans Shoes on High Street, Newport" loading="lazy">
            <figcaption><strong>South Wales Argus Vans (Nos.14–15):</strong> Delivery vans lined up outside the <em>Argus</em> building (now grassroots music venue <em>Le Pub</em>) and <em>Evans Shoes</em>, advertising “Newport Full Report and Arsenal Pictures.”</figcaption>
          </figure>
        </div>
      </aside>
    </div>

    {plate_figure("02_shrinking_street_and_vacancy", "Plate II: Expansion, Peak & Bulldozer: The Shrinking High Street", "<strong>Plate II:</strong> Active commercial frontages vs. permanently demolished plots and true commercial vacancy rate (1844–2026).")}

    <aside class="supplement-teaser" aria-label="Interactive Supplement I">
      <div>
        <div class="section-kicker" style="margin:0;">Special Supplement I · Full-Viewport Interactive Canvas</div>
        <h4>See All 114 Doors × 183 Years at Once in The High Street Tapestry</h4>
        <p>Explore 20,862 door-years on one canvas — spotlight any business (like <em>Burton</em> or <em>Argus</em>), switch to <em>Apparel</em>, <em>Hospitality</em>, or <em>Chains vs. Independents</em>, and see the 1935 &amp; 1972 clearances slice across the street.</p>
      </div>
      <a class="supplement-cta" href="./tapestry.html">Open Tapestry Supplement →</a>
    </aside>

    <div class="prose">
      <p>Between 1971 and 1973, construction of the Old Green Roundabout and its dual-carriageway slip roads severed High Street from Newport Bridge and Newport Castle, permanently bulldozing twenty-one property plots across three separate blocks. On the upper East side, <code>Nos.3–7</code>—including the 107-year-old <em>Old Green Hotel</em>, <em>A.J. Esdaile Opticians</em>, <em>Bannister &amp; Thatcher Chemists</em>, and the <em>Western Mail</em> offices—disappeared completely, leaving the <em>King’s Head</em> at the truncated northern edge. Opposite, on the West side north of Thomas Street, every plot from <code>No.63</code> to <code>No.70</code> (<em>Wallace &amp; Jones</em>, <em>Fussells Sports</em>, <em>National Fur Co.</em>, and <em>Deco-Mart</em>) and from <code>No.78</code> to <code>No.84</code> beyond Shaftesbury Street (<em>Jay’s Furnishing Stores</em>, <em>J. Fletcher Kyrle Antiques</em>, and <em>John Hall Tools</em>) was erased.</p>

      <p>That single road scheme comes with an important warning when reading old street records: if blank post-1972 entries were counted simply as empty shops, modern High Street would look half-abandoned, when in reality thirty-two historic plots across the 1894, 1935, 1947, and 1972 clearances were knocked down altogether (and <code>Nos.26–26a</code> were absorbed into Newport Market in 1979). Even counting only the buildings left standing, the shock of 1972 was unmistakable. Cut off from natural footfall off Newport Bridge and pulled south by the new Kingsway shopping centre, High Street saw the share of ground-floor businesses surviving a full decade fall from 67.7 per cent in the 1960s to an all-time low of 31.0 per cent in the 1970s, while empty shopfronts jumped from 1.4 per cent to 9.0 per cent.</p>

      <aside class="clipping-strip" aria-label="Lost High Street photographs before demolition">
        <div class="clipping-kicker">From the Photo Archive · Lost Frontages (1947 &amp; 1972 Clearances)</div>
        <div class="clipping-grid">
          <figure class="clipping-card is-photo">
            <img src="./media/photos/savoy_hotel_post_office.jpg" alt="Historic photograph of the Savoy Hotel alongside the General Post Office on High Street, Newport" loading="lazy">
            <figcaption><strong>The Savoy &amp; General Post Office (Nos.58–62):</strong> Before the <em>Savoy</em> (left) was demolished in 1947 to extend the Post Office across <code>Nos.58–62</code>. The surviving stone building reopened in 2025 as <em>The Corn Exchange</em>.</figcaption>
          </figure>
          <figure class="clipping-card is-photo">
            <img src="./media/photos/old_green_end_pre1972.jpg" alt="Historic photograph of the Evening Post corner and W.J. Redshaw at the Old Green end of High Street, Newport" loading="lazy">
            <figcaption><strong>The Lost Old Green End:</strong> The ornate Edwardian block housing the <em>Evening Post</em> corner and <em>W.J. Redshaw</em> before the 1971–73 Old Green Roundabout cleared the northern stretch of High Street.</figcaption>
          </figure>
        </div>
      </aside>
    </div>

    {plate_figure("04_street_anatomy_strip_map", "Plate IV: Door-by-Door: Four Eras of Newport High Street (1850–2026)", "<strong>Plate IV:</strong> Plot-by-plot spatial elevation across East and West sides across four benchmark eras (1850, 1910, 1960, and 2026).")}

    <!-- Interactive Door-by-Door Explorer -->
    <section class="interactive-panel" aria-labelledby="map-heading">
      <div class="section-kicker">Interactive Street Walk · Eight Benchmark Snapshots</div>
      <h3 id="map-heading" class="panel-title">Inspect Every Doorway Along East &amp; West Sides</h3>
      <p style="font-family:var(--font-sans); font-size:0.85rem; color:var(--ink-muted); margin-top:0;">Switch between eight benchmark years and hover or click any property tile from <strong>No.1</strong> to <strong>No.84</strong> to inspect its ground-floor occupant. Dashed crimson lines mark intersecting arcades and side streets.</p>
      <div class="quick-years" id="snap-year-btns"></div>
      <div class="inspector-box" id="plot-inspector" aria-live="polite">
        <div style="font-family:var(--font-sans); font-size:0.85rem; color:var(--ink-muted);">Hover or tap any numbered door tile below to inspect its historical occupant and trade classification.</div>
      </div>
      <div class="pavement-label">
        <span>East Side (“Left Side Down from Bridge”: Nos.1 → 33)</span>
        <span style="color:var(--accent-gold);">North (Bridge) → South (Westgate)</span>
      </div>
      <div class="plot-strip" id="strip-east"></div>
      <div class="pavement-label">
        <span>West Side (“Left Side Up from Bridge Street”: Nat. Prov. Bank &amp; Nos.34 → 84)</span>
        <span style="color:var(--accent-gold);">South (Bridge St) → North (Shaftesbury St)</span>
      </div>
      <div class="plot-strip" id="strip-west"></div>
    </section>

    <div class="prose">
      <h2 id="sec-modern">Extinction of the Clothes Shop and Rise of the Pub &amp; Hospitality Street (1980–2026)</h2>
      <p>Over the past forty-five years, pushed by out-of-town retail parks, online shopping, and big-name chains moving south into <em>Friars Walk</em> in 2015, High Street has turned itself completely inside out. One after another, the traditional shops that had defined Victorian and mid-century Newport disappeared. High Street’s last butcher, <em>Dewhurst</em> at <code>No.31</code>, closed after 1992 (replaced on the same spot by <em>Greggs</em> in 1994). Dedicated shoe shops vanished in the 1990s, followed by shoe-repairer <em>Footnotes</em> at <code>No.24a</code> in 2011. <em>W.H. Smith &amp; Son</em> left <code>Nos.35–35a</code> after sixty-two years in 1984—making way for <em>McDonald’s</em> in 1988—while <em>Tandy Electronics</em>, <em>Gamlins Music</em>, and eventually long-serving newsagent <em>Supercigs / Supernews</em> (<code>No.32</code>, after 2023) followed them into history.</p>

      <p>Most striking of all was what happened to clothes shops. Having filled forty-one per cent of the entire street in 1938 and thirty-seven per cent as late as 1960, clothing and footwear shrank to eight plots in 1985 and four in 2005. By 2012, for the first time since street directories began, there was not a single clothes or shoe shop left on Newport High Street; apart from a brief spell by handbag shop <em>Bibi Bags</em> at <code>No.28</code> between 2015 and 2017, the trade that once ruled the street has stood at zero for nine straight years through 2026.</p>

      <p>In place of everyday shopping, High Street rebuilt itself around food, drink, services, and nights out that you cannot get online. Diverse dining arrived early at <code>No.11a</code>, where <em>Moti Raj Tandoori Restaurant</em> opened in 1979, followed by <em>Mughal Empire</em> and <em>Popadoms</em> at <code>No.11</code> (trading continuously for twenty-four years since 2003), alongside fast-food mainstays <em>McDonald’s</em> and <em>Greggs</em>, convenience store <em>BR Stores</em>, and specialist grocer <em>Classic African Foods</em>. Around the turn of the millennium, a wave of late-night bars and clubs (<em>Yates’s Wine Lodge</em>, <em>Chicago Rock</em>, <em>Edwards</em>, <em>Reflex</em>, <em>The Old Monk</em>, <em>La Bamba</em>) briefly brought empty shopfronts all the way back down to zero in 2003, though frequent rebranding meant only about a third of businesses lasted a full ten years through the 1990s and 2010s.</p>

      <p>Out of that churn, however, a far more distinctive independent cultural corridor has taken root over the past decade. In 2017, grassroots music venue <em>Le Pub</em> moved into the old <em>South Wales Argus</em> press building at <code>Nos.14–15</code>, joining rock bar <em>McCann’s</em> (<code>No.10</code>) and historic pub survivors <em>Carpenters</em> (<code>No.9</code>) and <em>Ye Olde Murenger House</em> (<code>No.53</code>). Though <em>Ye Olde Murenger House</em> is often popularly cited as Newport’s oldest pub, it is not—earlier records link the building to a 1700s pub called the <em>Fleur de Lys</em>—and this archive specifically records the period it traded under the <em>Murenger House</em> name (from 1912 as a pub and restaurant, after confectioners Ewins used the building name from 1869). Along the regenerated Newport Market frontage, the four-plot stretch at <code>Nos.22–25</code>—revived as <em>Urban Tap House</em> and <em>Tiny Rebel</em> from 2015 to 2024—has transitioned in 2026 into <em>Low and Slow BBQ Restaurant</em>. Most symbolically of all, in 2025 the grand three-plot former <em>General Post Office</em> building at <code>Nos.60–62</code> reopened after years of post-nightclub dormancy as <em>The Corn Exchange</em> live music venue. Alongside hair and beauty studios (<em>Riff Raff</em>, <em>Harrison Rabbitt</em>, <em>VJ Nails</em>), <em>The Optic Shop</em>, charity and gaming outlets (<em>Tenovus</em>, <em>St David’s Hospice Care</em>, <em>Betfred</em>, <em>Stardust</em>), <em>Careers Wales</em>, and 162-year banking survivor <em>NatWest</em>, multi-plot hospitality and cultural venues now anchor fifty-six per cent of High Street’s occupied frontages. Commercial vacancy remains a genuine challenge—fourteen of fifty-five surviving commercial plots (25.5 per cent) stand vacant in 2026—yet that figure has already begun to ease from its 2025 peak of 29.1 per cent as larger historic buildings find new communal purpose.</p>

      <aside class="clipping-strip" aria-label="Modern High Street photograph showing Le Pub and Ye Olde Murenger House">
        <div class="clipping-kicker">Today · Press Row Reborn as Live Music &amp; Hospitality</div>
        <figure class="clipping-card is-photo">
          <img src="./media/photos/le_pub_nos14_15_modern.jpg" alt="Modern view of Le Pub inside the former South Wales Argus building at Nos.14-15 High Street, Newport, with Ye Olde Murenger House visible across the road" loading="lazy">
          <figcaption><strong>Le Pub (Nos.14–15) &amp; Ye Olde Murenger House (No.53):</strong> Grassroots music venue <em>Le Pub</em> glowing at dusk inside the red-brick former <em>South Wales Argus</em> building, looking south down High Street with <em>Ye Olde Murenger House</em> across the road. <em>Photo: December 2026.</em></figcaption>
        </figure>
      </aside>
    </div>

    {plate_figure("05_centurions_and_stalwarts", "Plate V: The Centurions & Stalwarts of High Street (1744–2026)", "<strong>Plate V:</strong> Lifespan timeline of twenty-six of High Street’s longest-running ground-floor inns, banks, and merchants.")}

    <aside class="supplement-teaser" aria-label="Interactive Supplement II">
      <div>
        <div class="section-kicker" style="margin:0;">Special Supplement II · Interactive Sankey Flow</div>
        <h4>Trace What Every Vanished Shop Turned Into (1860 → 2026)</h4>
        <p>Follow exact plot-by-plot transitions across eras — click any ribbon to see which former tailors became pubs or vacant units, and how the <em>South Wales Argus</em> and <em>General Post Office</em> became live music venues.</p>
      </div>
      <a class="supplement-cta" href="./flows.html">Open Trade Reincarnation →</a>
    </aside>


    <div class="prose">
      <h2 id="sec-two-sides">The Two Sides of High Street and Chameleon Doorways</h2>
      <p>Comparing the two sides of High Street shows a surprising split today. During the Edwardian peak of 1910, the longer West side (<code>Nat. Provincial Bank</code> and <code>Nos.34–84</code>) had fifty-three open ground-floor shops alongside thirty-seven on the East side (<code>Nos.1–33</code>), with barely two empty units on the entire street. Today, however, empty shops are spread very unevenly: in 2026, the East side has nine empty units against seventeen open ones (a <strong>34.6 per cent</strong> vacancy rate), more than double the West side’s five empty units against twenty-four open ones (<strong>17.2 per cent</strong>). While East-side vacancies tend to sit in smaller single-shop units such as <code>Nos.16–18</code>, <code>20–21</code>, and <code>27–28</code>, the West side is anchored by larger multi-plot venues and businesses including <em>NatWest</em>, <em>McDonald’s</em>, <em>Hogarths</em>, <em>Careers Wales</em>, and <em>The Corn Exchange</em>.</p>

      <p>Individual addresses also tell remarkably different stories of stability and reinvention. While <em>NatWest</em> (162 years) and <em>Ye Olde Murenger House</em> (114 years) stood firm, High Street’s most changeable address—<code>No.30</code>—cycled through <strong>twenty-eight distinct ground-floor occupants</strong> between 1844 and 2026: beginning with cabinet makers <em>D. Evans &amp; Sons</em> in 1844, becoming <em>Evans &amp; Richards’ “Bee Hive”</em> drapery in 1849, housing the <em>Society for Promoting Christian Knowledge</em>, <em>Tribe, Clarke &amp; Co.</em>, and the <em>National Bank of Wales</em> in the 1870s–1880s, serving nearly a century of footwear and menswear under <em>Cash &amp; Co.</em> (1895–1929), <em>Hodges &amp; Sons</em> (1930–1991), <em>Dunn &amp; Co.</em> (1992–97), and <em>Ciro Citterio</em> (1998–2005), before shifting through <em>Global</em> travel goods, <em>Ty Hafan</em> charity shop, and finally <em>BR Stores</em> in 2024–26. Across the street, <code>No.10</code> (26 distinct occupants), <code>No.22</code> (26), and <code>No.19</code> (25) proved similarly restless, turning over every six or seven years as High Street adapted to each new generation.</p>
    </div>

    {plate_figure("07_two_sides_and_chameleons", "Plate VII: The Two Sides of High Street & Chameleon Doorways", "<strong>Plate VII:</strong> East vs. West side comparison (1844–2026) and four landmark addresses that reinvented themselves across generations.")}

    <div class="prose">
      <h2 id="sec-ownership">Local Independents vs. National Chains: A U-Shaped History</h2>
      <p>Looking at who owned the shops across 182 years turns up a surprising twist on the usual complaint that modern British high streets have been taken over completely by big national chains. In 1845, every single open ground-floor shop on Newport High Street (57 of 57) was an independent local firm; by 1860, only the <em>General Post Office</em> was a national name alongside sixty Newport family businesses such as <em>Nappers</em>, <em>Henry Dew</em>, <em>James Ewins</em>, and <em>Mrs Morgan Evans</em>. Over the next hundred years, however, big-name chains steadily took over. High-street banks, chain tailors (<em>Montague Burton</em>, <em>John Collier</em>, <em>Alexandre</em>, <em>G.A. Dunn</em>), shoe chains (<em>Trueform</em>, <em>Stead &amp; Simpson</em>), and department stores (<em>British Home Stores</em>, <em>W.H. Smith</em>) pushed chain and public-body occupancy past half the street by 1960 (53.2 per cent, or forty-two of seventy-nine open frontages) and to an all-time share <strong>peak of 65.2 per cent in 1978</strong> (thirty of forty-six open frontages) after the 1972 clearance removed many smaller independent shops at the northern end.</p>

      <p>Yet when national fashion chains left traditional high streets for out-of-town retail parks and modern shopping centres after the 1980s, it was local independents who moved back in. By 2026, <strong>70.7 per cent of open ground-floor units</strong> (twenty-nine of forty-one) are once again run by local independent businesses, venues, and charities—from <em>Le Pub</em>, <em>McCann’s</em>, <em>The Corn Exchange</em>, and <em>Low and Slow BBQ</em> to <em>Popadoms</em>, <em>Riff Raff</em>, <em>The Optic Shop</em>, <em>BR Stores</em>, and <em>Classic African Foods</em>—leaving just twelve plots in the hands of national chains and public bodies (<em>NatWest</em>, <em>McDonald’s</em>, <em>Greggs</em>, <em>Betfred</em>, <em>Hogarths</em>, <em>Belvilla</em>, <em>Tenovus</em>, and <em>Careers Wales</em>). High Street has fewer shops than in its Edwardian heyday, yet in terms of who runs them it is far more locally owned today than it was in 1960.</p>
    </div>

    {plate_figure("08_independents_vs_chains", "Plate VIII: Local Independents vs. National Chains (1844–2026)", "<strong>Plate VIII:</strong> Share of active ground-floor frontages held by local independent businesses vs. national chains and public bodies (1844–2026).")}

    <section class="interactive-panel" id="sec-memory" aria-labelledby="memory-heading">
      <div class="section-kicker">Personal Postcard Generator · 1844–2026</div>
      <h3 id="memory-heading" class="panel-title">High Street in the Year You Were Born</h3>
      <p style="font-family:var(--font-sans); font-size:0.85rem; color:var(--ink-muted); margin-top:0;">Enter any year between <strong>1844</strong> and <strong>2026</strong> to see what Newport High Street looked like that year—which shops arrived and departed, how it compares to 2026, and a one-click walk down its shopfronts.</p>
      <div class="memory-controls">
        <label for="memory-year" style="font-family:var(--font-sans); font-size:0.85rem; font-weight:700;">Enter a year:</label>
        <div class="memory-input-group">
          <input id="memory-year" class="memory-year-input" type="number" min="1844" max="2026" value="1978" aria-label="Enter a year between 1844 and 2026">
          <button id="gen-memory-btn" type="button" class="memory-submit-btn">Generate Card</button>
        </div>
        <span style="font-family:var(--font-sans); font-size:0.78rem; color:var(--ink-muted);">Type any year (1844–2026) and press <strong>Generate Card</strong>.</span>
      </div>
      <div id="memory-card-preview" class="memory-card-preview" aria-live="polite"></div>
    </section>

    <section class="interactive-panel" id="sec-finder" aria-labelledby="finder-heading">
      <div class="section-kicker">Full Archival Lookup · 1744–2026</div>
      <h3 id="finder-heading" class="panel-title">Look Up Any Door or Search Any Business</h3>
      <p style="font-family:var(--font-sans); font-size:0.85rem; color:var(--ink-muted); margin-top:0;">Select a street number to view its complete chronological history, or type any business, person, or trade (e.g., <em>Burton</em>, <em>Chemist</em>, <em>Le Pub</em>, <em>Frost</em>) to search all 114 properties.</p>
      <div class="finder-controls">
        <select id="door-select" class="finder-select" aria-label="Select High Street address"></select>
        <input id="biz-search" class="finder-input" type="search" list="finder-suggestions" placeholder="Search any business, name, or trade (e.g. Burton, Chemist, Butcher, Le Pub)…" aria-label="Search businesses and trades">
        <datalist id="finder-suggestions">
          <option value="Burton"></option>
          <option value="South Wales Argus"></option>
          <option value="W.H. Smith"></option>
          <option value="British Home Stores"></option>
          <option value="Post Office"></option>
          <option value="King's Head"></option>
          <option value="Murenger"></option>
          <option value="Le Pub"></option>
          <option value="John Frost"></option>
          <option value="Butcher"></option>
          <option value="Chemist"></option>
          <option value="Bootmaker"></option>
          <option value="Tailor"></option>
          <option value="Draper"></option>
          <option value="Tobacconist"></option>
          <option value="Photographer"></option>
          <option value="Bank"></option>
          <option value="Cinema"></option>
        </datalist>
      </div>
      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:0.5rem; margin-block-end:0.65rem;">
        <div id="finder-status" style="font-family:var(--font-mono); font-size:0.78rem; color:var(--ink-muted);"></div>
        <button id="copy-door-link" type="button" class="action-pill">Copy link to this door</button>
      </div>
      <div id="finder-results" class="timeline-list"></div>
    </section>

    <div tabindex="0" role="region" aria-labelledby="trades-caption" class="table-wrapper">
      <table class="heritage-table">
        <caption id="trades-caption">First &amp; Last Recorded Year of Iconic High Street Trades</caption>
        <thead>
          <tr>
            <th scope="col">Trade Category</th>
            <th scope="col">First Recorded</th>
            <th scope="col">Last Recorded</th>
            <th scope="col">Peak Active Plots (Year)</th>
          </tr>
        </thead>
        <tbody>
          <tr><th scope="row">Pubs, Inns, Hotels &amp; Live Venues</th><td>1744</td><td>2026 (active)</td><td>18 plots (2023)</td></tr>
          <tr><th scope="row">Grocers, Tea &amp; Provisions</th><td>1808</td><td>2026 (active)</td><td>12 plots (1877)</td></tr>
          <tr><th scope="row">Ironmongers, Tools &amp; Hardware</th><td>1801</td><td>2020</td><td>5 plots (1848)</td></tr>
          <tr><th scope="row">Saddlers, Curriers &amp; Coachbuilders</th><td>1822</td><td>1926</td><td>4 plots (1849)</td></tr>
          <tr><th scope="row">Drapers, Milliners &amp; Fashion</th><td>1822</td><td>2017</td><td>13 plots (1957)</td></tr>
          <tr><th scope="row">Boot &amp; Shoemakers / Footwear</th><td>1822</td><td>2011</td><td>8 plots (1925)</td></tr>
          <tr><th scope="row">Chemists &amp; Pharmacies</th><td>1830</td><td>2007</td><td>4 plots (1847)</td></tr>
          <tr><th scope="row">Tailors, Clothiers &amp; Menswear</th><td>1835</td><td>2005</td><td>25 plots (1932)</td></tr>
          <tr><th scope="row">Booksellers, Stationers &amp; Newsagents</th><td>1838</td><td>2005</td><td>6 plots (1922)</td></tr>
          <tr><th scope="row">Butchers &amp; Meat Purveyors</th><td>1844</td><td>1992</td><td>5 plots (1898)</td></tr>
          <tr><th scope="row">Fishmongers &amp; Poulterers</th><td>1844</td><td>1978</td><td>1 plot (1844–1978)</td></tr>
          <tr><th scope="row">Music, Pianos, Radio &amp; Electronics</th><td>1847</td><td>1992</td><td>4 plots (1982)</td></tr>
          <tr><th scope="row">Tobacconists</th><td>1858</td><td>1991</td><td>4 plots (1937)</td></tr>
          <tr><th scope="row">Photographers &amp; Film Studios</th><td>1859</td><td>2000</td><td>1 plot (1859–2000)</td></tr>
          <tr><th scope="row">Cinemas (Electric Theatre / Rialto)</th><td>1911</td><td>1922</td><td>1 plot (1911–1922)</td></tr>
          <tr><th scope="row">Fast Food, Milk Bars &amp; Takeaways</th><td>1937</td><td>2026 (active)</td><td>6 plots (2008)</td></tr>
        </tbody>
      </table>
    </div>

    <div tabindex="0" role="region" aria-labelledby="decade-caption" class="table-wrapper">
      <table class="heritage-table">
        <caption id="decade-caption">Decadal Ground-Floor Ledger of Newport High Street (1850s–2020s)</caption>
        <thead>
          <tr>
            <th scope="col">Decade</th>
            <th scope="col">Avg Active Plots</th>
            <th scope="col">Avg Vacant Plots</th>
            <th scope="col">True Vacancy Rate</th>
            <th scope="col">10-Yr Ground-Floor Survival</th>
            <th scope="col">Era Summary</th>
          </tr>
        </thead>
        <tbody id="decade-tbody"></tbody>
      </table>
    </div>

    <div class="prose">
      <h2 id="sec-research">Research Notes: How This Archive Was Compiled</h2>
      <div class="source-ribbon" aria-label="Archival source coverage across 1744 to 2026">
        <div class="source-era" style="border-block-start-color:#7C1F16;">
          <div class="se-yrs">1744–1821</div>
          <div class="se-name">Early Newspapers</div>
          <div class="se-desc"><em>Gloucester Journal</em> notices capturing coaching inns, auctions &amp; posting houses.</div>
        </div>
        <div class="source-era" style="border-block-start-color:#9A7432;">
          <div class="se-yrs">1822–1860s</div>
          <div class="se-name">Unnumbered Directories</div>
          <div class="se-desc"><em>Pigot’s</em> &amp; early trade lists cross-referenced against <em>Monmouthshire Merlin</em> adverts.</div>
        </div>
        <div class="source-era" style="border-block-start-color:#1B5742;">
          <div class="se-yrs">1870s–1970s</div>
          <div class="se-name">Newport Library Directories</div>
          <div class="se-desc">Systematic door-by-door street directories; ground-floor shops &amp; noted chambers.</div>
        </div>
        <div class="source-era" style="border-block-start-color:#274059;">
          <div class="se-yrs">1980s–2000s</div>
          <div class="se-name">Goad Insurance Maps</div>
          <div class="se-desc">Retail footprint plans filling the post-directory era, supplemented by phone books.</div>
        </div>
        <div class="source-era" style="border-block-start-color:#2E6B6E;">
          <div class="se-yrs">2010s–2026</div>
          <div class="se-name">Contemporary Surveys</div>
          <div class="se-desc">Direct observation, Street View &amp; local press tracking modern hospitality &amp; venues.</div>
        </div>
      </div>
      <p>Building this continuous timeline of High Street required years of manual checking and cross-referencing across overlapping historical sources. Prior to the arrival of trade directories, eighteenth-century evidence comes from advertisements published in early regional newspapers such as <em>The Gloucester Journal</em>, which offer invaluable glimpses of High Street’s earliest inns, auctions, and coaching houses. The first street directories appeared in 1822, but between 1822 and the mid-1860s most entries lacked numbered street addresses; placing businesses onto specific plots during those decades meant cross-referencing directory names against contemporary advertisements in the <em>Monmouthshire Merlin</em>.</p>

      <p>From the 1870s onwards, the backbone of the dataset was compiled by working systematically through every surviving street directory in Newport Library, recording each business predominantly with a focus on ground-floor shops while also noting many upper-floor tenants in the street’s named chambers. Where directories had missing years or gaps, entries were either inferred with care or cross-referenced against newspaper advertisements. When street directories ceased publication in the 1970s, <strong>Goad insurance maps</strong> became a primary source for tracking the 1980s through the 2000s; telephone directories and the <em>Yellow Pages</em> were also consulted, though they yielded little useful detail for filling specific gaps.</p>

      <p>Throughout the master spreadsheet, any entry marked with a question mark (<code>?</code>) indicates that a business was likely trading on that plot at the time, though it cannot be confirmed beyond doubt. Similarly, while other businesses and residents are known to have been active on High Street in the late eighteenth and early nineteenth centuries, they have been omitted where they cannot be pinpointed reliably to a specific property.</p>

      <h2>How the Numbers Were Worked Out</h2>
      <p>Every single entry in the spreadsheet was sorted into ten broad trade groups and thirty-four specific trades, with nothing left out. Because the research focused mainly on ground-floor shops, all of the figures in this report—such as the share of each trade, how many shops were open, how long businesses lasted, and how many survived from one decade to the next—are based strictly on ground-floor occupants. Upstairs offices and named <em>Chambers</em> were only jotted down when old directories or adverts happened to mention them, so they are included here as interesting background rather than a way of judging whether there are more or fewer upstairs tenants today.</p>

      <p>In the same way, buildings that were knocked down for road schemes (<code>Nos.1–2</code> in 1893–96; <code>Nos.71–77</code> in 1935–36; <code>Nos.58–59</code> when the Savoy was demolished to extend the Post Office across <code>Nos.58–62</code> in 1947; and <code>Nos.3–7</code>, <code>63–70</code>, and <code>78–84</code> for the Old Green Roundabout in 1971–73) or turned into something other than a shop (<code>Nos.26–26a</code> into Newport Market and <code>No.7-8</code> into flats) are kept completely separate from empty shops. That way, the vacancy figures only count genuine empty shopfronts among the buildings still standing. And because records before 1844 mostly come from early newspaper adverts and trade lists rather than door-by-door street directories, the percentage charts start in 1844, while 1744–1843 forms High Street’s Georgian opening chapter.</p>
    </div>

    <footer style="border-block-start: 3px double var(--rule); margin-block-start: 2.5rem; padding-block-start: 1.25rem; display:flex; flex-wrap:wrap; justify-content:space-between; gap:1rem; font-family:var(--font-sans); font-size:0.82rem; color:var(--ink-muted);">
      <span><strong>Newport Cornucopia</strong> · Newport High Street Archival Report (1744–2026)</span>
      <span>Ground-Floor Commercial Analysis &amp; Eight Archival Plates</span>
    </footer>
  </article>

  <button id="back-to-top" class="back-to-top" type="button" aria-label="Back to top" title="Back to top">
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
      <path d="M9 14V4M9 4L4.5 8.5M9 4L13.5 8.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
  </button>

  <dialog id="plate-lightbox" class="plate-lightbox" closedby="any" aria-labelledby="lightbox-title">
    <div class="lightbox-bar">
      <strong id="lightbox-title">Archival Plate</strong>
      <button id="lightbox-close" type="button" class="lightbox-close">Close ×</button>
    </div>
    <div class="lightbox-body">
      <img id="lightbox-img" src="" alt="">
    </div>
  </dialog>

  <script>
    const DATA = {payload_json};

    const SECTOR_COLORS = {{
      "Apparel, Drapery & Footwear": "#7C1F16",
      "Home, Hardware & Craft Makers": "#A65A2A",
      "Food, Grocery & Provisions": "#C89632",
      "Specialist Retail, Print & Luxury": "#2E6B6E",
      "Finance, Legal & Professional": "#274059",
      "Civic, Postal, Media & Utilities": "#6E5073",
      "Health, Optical & Personal Care": "#547D58",
      "Charity, Discount & Betting": "#C86446",
      "Cafes, Dining & Fast Food": "#DF8A3B",
      "Pubs, Inns, Hotels & Nightlife": "#1B5742"
    }};

    const STATE_BG = {{
      "Vacant": "#D94E3B",
      "Rebuilding": "#D1B375",
      "Market/Residential": "#7A8B99",
      "Demolished": "#CFC5B2",
      "Unknown": "#E6DEC9",
      "Blank": "#F0E9D8"
    }};

    const DECADE_NOTES = {{
      "1850s": "Early Victorian market town: grocers, drapers, saddlers & coaching inns",
      "1860s": "Arcade construction, curriers, bootmakers & Provincial Bank corner (1865)",
      "1870s": "National Provincial Bank moves in (1870) & rebuilding of mid-street blocks",
      "1880s": "Booming port wealth; 79 active plots, 0.1% vacancy, coffee taverns",
      "1890s": "Street widening & northern Shaftesbury extension (Nos.75–84)",
      "1900s": "All-time peak (93 active shops); Marks & Spencer 1d Bazaar (1908)",
      "1910s": "Newport Electric Theatre cinema opens; high WWI ground-floor stability",
      "1920s": "W.H. Smith replaces Cordey's; Montague Burton & national multiples grow",
      "1930s": "Apparel hits 41% of street; Nos.71–77 cleared for Shaftesbury St",
      "1940s": "Wartime freeze (85% 10-yr survival); BHS & Cadbury's Food Hints Shop",
      "1950s": "Post-war full occupancy (1% vacancy); milk bars, radio & TV dealers",
      "1960s": "Wimpy Bar, C&A Modes & boutiques; calm before the 1972 road scheme",
      "1970s": "1971–72 Old Green bulldozer erases 21 plots; survival plunges to 31%",
      "1980s": "McDonald's arrives (1988); traditional food & drapery retreat",
      "1990s": "Recession vacancy (15.6%) & rapid pub/bar rebranding wave",
      "2000s": "Millennium nightlife boom; vacancy drops to 0% in 2003",
      "2010s": "Friars Walk shift (2015); last clothing shop closes; Le Pub & Tiny Rebel",
      "2020s": "Hospitality & dining hit 56%; Corn Exchange music venue opens (2025)"
    }};

    const slider = document.getElementById('yr-slider');
    const yrDisplay = document.getElementById('yr-display');
    const yrEra = document.getElementById('yr-era');
    const yrMeta = document.getElementById('yr-meta');
    const barsContainer = document.getElementById('sector-bars');
    const quickBar = document.getElementById('quick-years-bar');
    const playBtn = document.getElementById('play-timelapse');
    let playTimer = null;

    function stopTimelapse() {{
      if (playTimer) {{
        clearInterval(playTimer);
        playTimer = null;
      }}
      if (playBtn) {{
        playBtn.textContent = '▶ Play 1844–2026';
        playBtn.setAttribute('aria-pressed', 'false');
      }}
    }}

    if (playBtn) {{
      playBtn.addEventListener('click', () => {{
        if (playTimer) {{
          stopTimelapse();
          return;
        }}
        let cur = Number(slider.value);
        if (cur >= 2026) cur = 1844;
        playBtn.textContent = '⏸ Pause';
        playBtn.setAttribute('aria-pressed', 'true');
        playTimer = setInterval(() => {{
          cur += 1;
          if (cur > 2026) {{
            stopTimelapse();
            return;
          }}
          slider.value = cur;
          renderYear(cur, false);
        }}, 120);
      }});
    }}

    const QUICK_YRS = [1845, 1875, 1906, 1927, 1938, 1960, 1973, 1988, 2003, 2018, 2026];
    QUICK_YRS.forEach(y => {{
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'quick-btn';
      b.textContent = y;
      b.addEventListener('click', () => {{
        stopTimelapse();
        slider.value = y;
        renderYear(y, true);
      }});
      quickBar.appendChild(b);
    }});

    function eraName(y) {{
      if (y < 1870) return "Early/Mid-Victorian Market Street";
      if (y < 1901) return "Late-Victorian Port & Arcade Expansion";
      if (y < 1919) return "Edwardian Peak & WWI";
      if (y < 1940) return "Interwar Chain Tailors & Street Widening";
      if (y < 1971) return "Post-War Austerity to Mid-Century Boom";
      if (y < 1995) return "Post-Old Green Demolition & Retail Shift";
      if (y < 2015) return "Millennium Nightlife & Hospitality Wave";
      return "Contemporary Hospitality, Salons & Live Music";
    }}

    function renderYear(yr, syncHash) {{
      const yd = DATA.yearly[String(yr)];
      if (!yd) return;
      yrDisplay.textContent = yr;
      yrEra.textContent = eraName(yr);
      const denom = yd.active_plots + yd.vacant;
      const vacPct = denom > 0 ? ((100 * yd.vacant) / denom).toFixed(1) : "0.0";
      yrMeta.textContent = `Active Frontages: ${{yd.active_plots}} · Distinct Ground-Floor Shops: ${{yd.distinct_businesses}} · Vacant: ${{yd.vacant}} (${{vacPct}}%)`;

      Array.from(quickBar.children).forEach(btn => {{
        btn.setAttribute('aria-pressed', Number(btn.textContent) === Number(yr) ? 'true' : 'false');
      }});

      const tot = Math.max(1, yd.active_plots);
      const ordered = [...DATA.sectors].sort((a, b) => yd.sectors[b] - yd.sectors[a]);
      barsContainer.innerHTML = ordered.map(sec => {{
        const cnt = yd.sectors[sec] || 0;
        const pct = ((100 * cnt) / tot).toFixed(1);
        const col = SECTOR_COLORS[sec] || "#274059";
        return `<div class="bar-row">
          <div style="font-weight:700;">${{sec}}</div>
          <div class="bar-track-wrap"><div class="bar-fill" style="width:${{pct}}%; background:${{col}};"></div></div>
          <div class="bar-val"><strong>${{cnt}}</strong> (${{pct}}%)</div>
        </div>`;
      }}).join('');
      if (syncHash) {{
        history.replaceState(null, '', `#year=${{yr}}`);
      }}
    }}

    slider.addEventListener('input', () => {{
      stopTimelapse();
      renderYear(Number(slider.value), true);
    }});
    renderYear(1910, false);

    // Door-by-Door Plot Inspector
    const snapBtnsWrap = document.getElementById('snap-year-btns');
    const stripEast = document.getElementById('strip-east');
    const stripWest = document.getElementById('strip-west');
    const inspector = document.getElementById('plot-inspector');

    function jumpToDoor(addr) {{
      if (!DATA.doors[addr]) return;
      doorSelect.value = addr;
      bizSearch.value = '';
      renderDoorTimeline(addr, true);
      const secEl = document.getElementById('sec-finder');
      if (secEl) secEl.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
    }}

    function showPlotDetail(yr, item) {{
      const col = SECTOR_COLORS[item.c] || STATE_BG[item.c] || "#888";
      const lm = item.l ? ` <span style="color:var(--accent); font-weight:700;">(Next to ${{item.l}})</span>` : "";
      const hasDoor = Boolean(DATA.doors[item.a]);
      const jumpBtn = hasDoor ? `<button type="button" class="action-pill" data-jump-door="${{item.a}}" style="margin-top:0.5rem;">View full 1744–2026 history for ${{item.a}} ↓</button>` : "";
      inspector.innerHTML = `
        <div style="display:flex; flex-wrap:wrap; justify-content:space-between; gap:0.5rem; font-family:var(--font-sans);">
          <div>
            <span style="display:inline-block; width:11px; height:11px; border-radius:2px; background:${{col}}; margin-right:6px;"></span>
            <strong style="font-size:1rem;">${{item.a}} (${{item.s}} Side) in ${{yr}}</strong>${{lm}}
          </div>
          <span style="font-family:var(--font-mono); font-size:0.78rem; font-weight:700; color:var(--accent);">${{item.c}} — ${{item.t}}</span>
        </div>
        <div style="font-family:var(--font-body); font-size:0.95rem; margin-top:0.35rem;">${{item.o}}</div>
        ${{jumpBtn}}
      `;
      const btn = inspector.querySelector('[data-jump-door]');
      if (btn) btn.addEventListener('click', () => jumpToDoor(item.a));
    }}

    function renderStripMap(yr) {{
      Array.from(snapBtnsWrap.children).forEach(b => {{
        b.setAttribute('aria-pressed', Number(b.textContent) === Number(yr) ? 'true' : 'false');
      }});
      const items = DATA.snapshots[String(yr)] || [];
      stripEast.innerHTML = '';
      stripWest.innerHTML = '';

      items.forEach(item => {{
        const target = item.s === 'East' ? stripEast : stripWest;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'plot-tile';
        const bg = SECTOR_COLORS[item.c] || STATE_BG[item.c] || '#EFE7D6';
        const isDark = Boolean(SECTOR_COLORS[item.c]) || item.c === 'Vacant' || item.c === 'Market/Residential';
        btn.style.background = bg;
        btn.style.color = isDark ? '#FFFFFF' : '#5A4E3F';
        if (item.c === 'Demolished') {{
          btn.style.backgroundImage = 'repeating-linear-gradient(45deg, #d8ceb8, #d8ceb8 4px, #bfb39b 4px, #bfb39b 6px)';
        }}
        const shortAddr = item.a.replace('No.', '').trim().replace('Nat. Provincial Bank', 'NPB').replace("Prince's Chambers", 'PC');
        btn.textContent = shortAddr;
        btn.title = `${{item.a}} (${{yr}}): ${{item.o}}`;
        btn.addEventListener('mouseenter', () => showPlotDetail(yr, item));
        btn.addEventListener('focus', () => showPlotDetail(yr, item));
        btn.addEventListener('click', () => showPlotDetail(yr, item));
        target.appendChild(btn);

        if (item.l && !item.l.startsWith('End of')) {{
          const div = document.createElement('span');
          div.className = 'landmark-divider';
          div.title = item.l;
          target.appendChild(div);
        }}
      }});
    }}

    DATA.benchmark_years.forEach(yr => {{
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'quick-btn';
      b.textContent = yr;
      b.addEventListener('click', () => renderStripMap(yr));
      snapBtnsWrap.appendChild(b);
    }});
    renderStripMap(1910);

    const tbody = document.getElementById('decade-tbody');
    tbody.innerHTML = DATA.decade_churn.map(d => `
      <tr>
        <th scope="row">${{d.decade}}</th>
        <td>${{d.avg_active_plots}}</td>
        <td>${{d.avg_vacant_plots}}</td>
        <td><strong>${{d.vacancy_rate_pct}}%</strong></td>
        <td>${{d.survival_rate_pct}}% (${{d.survived}}/${{d.biz_start}})</td>
        <td>${{DECADE_NOTES[d.decade] || ""}}</td>
      </tr>
    `).join('');

    // Door & Business Finder
    const doorSelect = document.getElementById('door-select');
    const bizSearch = document.getElementById('biz-search');
    const finderStatus = document.getElementById('finder-status');
    const finderResults = document.getElementById('finder-results');

    const doorKeys = Object.keys(DATA.doors);
    doorKeys.forEach(addr => {{
      const opt = document.createElement('option');
      opt.value = addr;
      opt.textContent = addr;
      doorSelect.appendChild(opt);
    }});
    if (doorKeys.includes('No.30')) doorSelect.value = 'No.30';

    const copyDoorBtn = document.getElementById('copy-door-link');
    if (copyDoorBtn) {{
      copyDoorBtn.addEventListener('click', () => {{
        const url = `${{window.location.origin}}${{window.location.pathname}}#door=${{encodeURIComponent(doorSelect.value)}}`;
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(url).catch(() => {{}});
        }}
        history.replaceState(null, '', `#door=${{encodeURIComponent(doorSelect.value)}}`);
        copyDoorBtn.textContent = '✓ Link copied';
        setTimeout(() => {{ copyDoorBtn.textContent = 'Copy link to this door'; }}, 1800);
      }});
    }}

    function renderDoorTimeline(addr, syncHash) {{
      const blocks = DATA.doors[addr] || [];
      finderStatus.textContent = `Showing ${{blocks.length}} recorded periods for ${{addr}} (newest first):`;
      finderResults.innerHTML = blocks.map(([sy, ey, occ, sec]) => {{
        const col = SECTOR_COLORS[sec] || STATE_BG[sec] || '#9A7432';
        const yrSpan = sy === ey ? `${{sy}}` : `${{sy}}–${{ey}}`;
        const badge = occ.includes('?') ? '<span class="uncertain-badge" title="Marked with ? in archival spreadsheet — likely trading, unconfirmed">Unconfirmed ?</span>' : '';
        return `<div class="timeline-item" style="border-inline-start-color:${{col}};">
          <div class="tl-years">${{yrSpan}}</div>
          <div><strong>${{occ.split('\\n').join(' · ')}}</strong>${{badge}}<br><span style="font-family:var(--font-sans); font-size:0.76rem; color:var(--ink-muted);">${{sec}}</span></div>
        </div>`;
      }}).join('');
      if (syncHash) {{
        history.replaceState(null, '', `#door=${{encodeURIComponent(addr)}}`);
      }}
    }}

    function runBusinessSearch(query) {{
      const q = query.trim().toLowerCase();
      if (!q) {{
        renderDoorTimeline(doorSelect.value, false);
        return;
      }}
      const matches = [];
      for (const [addr, blocks] of Object.entries(DATA.doors)) {{
        for (const [sy, ey, occ, sec] of blocks) {{
          if (occ.toLowerCase().includes(q) || sec.toLowerCase().includes(q)) {{
            matches.push({{ addr, sy, ey, occ, sec }});
          }}
        }}
      }}
      matches.sort((a, b) => b.ey - a.ey || a.addr.localeCompare(b.addr));
      const shown = matches.slice(0, 120);
      finderStatus.textContent = `Found ${{matches.length}} matching records for "${{query}}"${{matches.length > 120 ? ' (showing first 120)' : ''}}:`;
      finderResults.innerHTML = shown.map(m => {{
        const col = SECTOR_COLORS[m.sec] || STATE_BG[m.sec] || '#9A7432';
        const yrSpan = m.sy === m.ey ? `${{m.sy}}` : `${{m.sy}}–${{m.ey}}`;
        const badge = m.occ.includes('?') ? '<span class="uncertain-badge" title="Marked with ? in archival spreadsheet — likely trading, unconfirmed">Unconfirmed ?</span>' : '';
        return `<div class="timeline-item" style="border-inline-start-color:${{col}};">
          <div class="tl-years">${{m.addr}}<br>${{yrSpan}}</div>
          <div><strong>${{m.occ.split('\\n').join(' · ')}}</strong>${{badge}}<br><span style="font-family:var(--font-sans); font-size:0.76rem; color:var(--ink-muted);">${{m.sec}}</span></div>
        </div>`;
      }}).join('') || '<div style="font-family:var(--font-sans); font-size:0.86rem; color:var(--ink-muted);">No matching records found.</div>';
    }}

    doorSelect.addEventListener('change', () => {{
      bizSearch.value = '';
      renderDoorTimeline(doorSelect.value, true);
    }});
    bizSearch.addEventListener('input', () => runBusinessSearch(bizSearch.value));
    renderDoorTimeline(doorSelect.value, false);

    // URL Hash Deep-Linking (#door=No.30 or #year=1938)
    function applyHashRoute(isInitial) {{
      const h = window.location.hash.replace(/^#/, '');
      if (!h) return;
      const params = new URLSearchParams(h);
      const yrParam = params.get('year');
      if (yrParam) {{
        const yNum = Number(yrParam);
        if (yNum >= 1844 && yNum <= 2026) {{
          slider.value = yNum;
          renderYear(yNum, false);
        }}
      }}
      const doorParam = params.get('door');
      if (doorParam && DATA.doors[doorParam]) {{
        doorSelect.value = doorParam;
        bizSearch.value = '';
        renderDoorTimeline(doorParam, false);
        const secEl = document.getElementById('sec-finder');
        if (secEl) {{
          const doScroll = () => secEl.scrollIntoView({{ behavior: isInitial ? 'auto' : 'smooth', block: 'start' }});
          doScroll();
          if (isInitial) {{
            window.addEventListener('load', doScroll, {{ once: true }});
            setTimeout(doScroll, 250);
          }}
        }}
      }}
    }}
    applyHashRoute(true);
    window.addEventListener('hashchange', () => applyHashRoute(false));

    // Mobile Lightbox Zoom (<dialog closedby="any"> + Safari fallback)
    const lightbox = document.getElementById('plate-lightbox');
    const lightboxImg = document.getElementById('lightbox-img');
    const lightboxTitle = document.getElementById('lightbox-title');
    const lightboxClose = document.getElementById('lightbox-close');

    if (lightbox && lightboxImg && lightboxClose) {{
      document.querySelectorAll('.plate-frame img, .clipping-card img').forEach(img => {{
        img.addEventListener('click', () => {{
          lightboxImg.src = img.src;
          lightboxImg.alt = img.alt;
          lightboxTitle.textContent = img.alt || 'Archival Plate';
          lightbox.showModal();
        }});
      }});
      lightboxClose.addEventListener('click', () => lightbox.close());
      if (!('closedBy' in HTMLDialogElement.prototype)) {{
        lightbox.addEventListener('click', e => {{
          if (e.target === lightbox) lightbox.close();
        }});
      }}
    }}

    // High Street in the Year You Were Born — Personal Memory Card Generator
    const memYearInput = document.getElementById('memory-year');
    const memPreview = document.getElementById('memory-card-preview');
    const genMemBtn = document.getElementById('gen-memory-btn');
    let lastMemState = null;

    function cleanShopName(occ) {{
      return occ.split('\\n')[0].split('|')[0].trim();
    }}

    function canonicalShopKey(nm) {{
      let s = nm.toLowerCase().replace(/['’]/g, '').replace(/&/g, ' and ').replace(/[^a-z0-9\\s]/g, ' ').replace(/\\s+/g, ' ').trim();
      if (s.includes('post office')) return 'general post office';
      if (s.includes('tredegar arms')) return 'tredegar arms';
      if (s.includes('greyhound')) return 'greyhound';
      if (s.includes('kings head')) return 'kings head';
      if (s.includes('murenger')) return 'murenger house';
      if (s.includes('carpenters arms') || s === 'carpenters') return 'carpenters arms';
      if (s.includes('national provincial') || s.includes('natwest') || s.includes('national westminster')) return 'natwest';
      s = s.replace(/^(the|ye olde)\\s+/, '');
      s = s.replace(/\\s+(hotel|inn|tavern|pub|bar|ltd|limited|and co|and sons|and son|co|sons|son|bros|brothers|stores|store|shop|cafe|restaurant|wales|newport)+$/g, '').trim();
      s = s.replace(/\\s+(hotel|inn|tavern|pub|bar|ltd|limited|and co|and sons|and son|co|sons|son|bros|brothers)+$/g, '').trim();
      return s;
    }}

    function getArrivalsAndDepartures(yr) {{
      const arrivals = [];
      const departures = [];
      const seenArr = new Set();
      const seenDep = new Set();

      for (const [addr, blocks] of Object.entries(DATA.doors)) {{
        const asc = [...blocks].reverse();
        const nameSpans = new Map();
        for (const [sy, ey, occ, sec] of asc) {{
          if (!SECTOR_COLORS[sec]) continue;
          const nm = cleanShopName(occ);
          const key = canonicalShopKey(nm);
          if (!key || key === 'unknown' || key === 'blank') continue;
          if (!nameSpans.has(key)) {{
            nameSpans.set(key, {{ nm, sec, first: sy, last: ey }});
          }} else {{
            const cur = nameSpans.get(key);
            cur.first = Math.min(cur.first, sy);
            cur.last = Math.max(cur.last, ey);
            if (yr >= sy && yr <= ey) cur.nm = nm;
          }}
        }}
        for (const [key, info] of nameSpans.entries()) {{
          if (info.first === yr && !seenArr.has(key)) {{
            seenArr.add(key);
            arrivals.push({{ addr, occ: info.nm, sec: info.sec, span: info.last - info.first + 1 }});
          }}
          if (info.last === yr && yr < 2026 && !seenDep.has(key)) {{
            seenDep.add(key);
            departures.push({{ addr, occ: info.nm, sec: info.sec, span: info.last - info.first + 1 }});
          }}
        }}
      }}
      arrivals.sort((a, b) => b.span - a.span || a.addr.localeCompare(b.addr));
      departures.sort((a, b) => b.span - a.span || a.addr.localeCompare(b.addr));
      return {{
        arrivals: arrivals.slice(0, 4),
        departures: departures.slice(0, 4),
        totalArr: arrivals.length,
        totalDep: departures.length
      }};
    }}

    function renderMemoryCard(yr) {{
      const y = Math.max(1844, Math.min(2026, Number(yr) || 1978));
      memYearInput.value = y;
      const yd = DATA.yearly[String(y)];
      const yd26 = DATA.yearly['2026'];
      if (!yd || !yd26) return;

      const denom = yd.active_plots + yd.vacant;
      const vacPct = denom > 0 ? ((100 * yd.vacant) / denom).toFixed(1) : '0.0';
      const denom26 = yd26.active_plots + yd26.vacant;
      const vacPct26 = denom26 > 0 ? ((100 * yd26.vacant) / denom26).toFixed(1) : '0.0';

      const topSectors = [...DATA.sectors]
        .map(s => [s, yd.sectors[s] || 0])
        .filter(([, c]) => c > 0)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3);

      const {{ arrivals, departures, totalArr, totalDep }} = getArrivalsAndDepartures(y);

      const appY = yd.sectors['Apparel, Drapery & Footwear'] || 0;
      const app26 = yd26.sectors['Apparel, Drapery & Footwear'] || 0;
      const hospY = (yd.sectors['Pubs, Inns, Hotels & Nightlife'] || 0) + (yd.sectors['Cafes, Dining & Fast Food'] || 0);
      const hosp26 = (yd26.sectors['Pubs, Inns, Hotels & Nightlife'] || 0) + (yd26.sectors['Cafes, Dining & Fast Food'] || 0);

      lastMemState = {{
        y, era: eraName(y),
        activePlots: yd.active_plots, distinct: yd.distinct_businesses, vac: yd.vacant, vacPct,
        active26: yd26.active_plots, vac26: yd26.vacant, vacPct26,
        appY, app26, hospY, hosp26,
        topSectors, arrivals, departures, totalArr, totalDep
      }};

      const topHtml = topSectors.map(([s, c], idx) =>
        `<li style="justify-content:space-between; align-items:center;${{idx < topSectors.length - 1 ? ' border-bottom:1px dotted var(--rule-light); padding-bottom:0.35rem;' : ''}}"><span style="display:inline-flex; align-items:center; gap:0.45rem;"><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${{SECTOR_COLORS[s]}};flex:none;"></span><span>${{s}}</span></span><strong style="font-family:var(--font-mono); white-space:nowrap;">${{c}} ${{c === 1 ? 'plot' : 'plots'}}</strong></li>`
      ).join('');

      const arrHtml = arrivals.length
        ? arrivals.map(a => `<li><span class="mc-door">${{a.addr}}</span><span><strong>${{a.occ}}</strong></span></li>`).join('')
        : '<li style="color:var(--ink-muted);">No new shop openings recorded this year.</li>';

      const depHtml = y === 2026
        ? '<li style="color:var(--ink-muted);">Current year — active roster as of 2026.</li>'
        : (departures.length
            ? departures.map(d => `<li><span class="mc-door">${{d.addr}}</span><span><strong>${{d.occ}}</strong> <span style="color:var(--ink-muted); font-size:0.74rem;">(${{d.span}}y)</span></span></li>`).join('')
            : '<li style="color:var(--ink-muted);">No departures recorded this year.</li>');

      memPreview.innerHTML = `
        <div class="mc-head">
          <div>
            <div style="font-family:var(--font-mono); font-size:0.7rem; font-weight:700; color:var(--accent); letter-spacing:0.1em; text-transform:uppercase;">Newport Cornucopia · High Street Memory Card</div>
            <h4 class="mc-title">Newport High Street in ${{y}}</h4>
          </div>
          <div style="display:flex; flex-wrap:wrap; align-items:center; gap:0.5rem;">
            <span class="era-badge">${{eraName(y)}}</span>
            <button type="button" id="dl-memory-png" class="mc-subtle-btn" title="Download this memory card as a PNG postcard">↓ Save PNG</button>
          </div>
        </div>
        <div class="mc-grid">
          <div class="mc-box" style="border-inline-start:4px solid var(--accent-gold);">
            <h4>The Street in ${{y}}</h4>
            <p style="margin:0 0 0.65rem; padding-bottom:0.5rem; border-bottom:1px dotted var(--rule-light);"><strong>${{yd.active_plots}} active frontages</strong> (${{yd.distinct_businesses}} distinct ground-floor shops) · <strong>${{yd.vacant}} vacant</strong> (${{vacPct}}%).</p>
            <ul class="mc-shops" style="gap:0.5rem;">${{topHtml}}</ul>
          </div>
          <div class="mc-box">
            <h4>Arrived &amp; Departed in ${{y}}</h4>
            <div style="font-family:var(--font-mono); font-size:0.68rem; font-weight:700; color:#1B5742; text-transform:uppercase; margin-bottom:0.2rem;">Opened (${{totalArr}} recorded)</div>
            <ul class="mc-shops" style="margin-bottom:0.55rem;">${{arrHtml}}</ul>
            <div style="font-family:var(--font-mono); font-size:0.68rem; font-weight:700; color:var(--accent); text-transform:uppercase; margin-bottom:0.2rem;">Final Year (${{totalDep}} recorded)</div>
            <ul class="mc-shops">${{depHtml}}</ul>
          </div>
          <div class="mc-box" style="border-inline-start:4px solid var(--accent-gold);">
            <h4>${{y}} vs. Today (2026)</h4>
            <ul class="mc-shops" style="gap:0.5rem;">
              <li style="justify-content:space-between; border-bottom:1px dotted var(--rule-light); padding-bottom:0.35rem;"><span>Active frontages</span><strong style="font-family:var(--font-mono); white-space:nowrap;">${{yd.active_plots}} → ${{yd26.active_plots}}</strong></li>
              <li style="justify-content:space-between; border-bottom:1px dotted var(--rule-light); padding-bottom:0.35rem;"><span>Clothes &amp; shoe shops</span><strong style="font-family:var(--font-mono); color:var(--accent); white-space:nowrap;">${{appY}} → ${{app26}}</strong></li>
              <li style="justify-content:space-between; border-bottom:1px dotted var(--rule-light); padding-bottom:0.35rem;"><span>Pubs, music &amp; dining</span><strong style="font-family:var(--font-mono); color:#1B5742; white-space:nowrap;">${{hospY}} → ${{hosp26}}</strong></li>
              <li style="justify-content:space-between; border-bottom:1px dotted var(--rule-light); padding-bottom:0.35rem;"><span>Vacant shopfronts</span><strong style="font-family:var(--font-mono); white-space:nowrap;">${{yd.vacant}} → ${{yd26.vacant}}</strong></li>
              <li style="justify-content:space-between;"><span>Vacancy rate</span><strong style="font-family:var(--font-mono); white-space:nowrap;">${{vacPct}}% → ${{vacPct26}}%</strong></li>
            </ul>
          </div>
        </div>
        <div class="mc-cta-bar">
          <div style="font-family:var(--font-sans); font-size:0.86rem;">
            <strong style="font-family:var(--font-headline); font-size:1.05rem; display:block;">See every shopfront along East &amp; West sides in ${{y}}</strong>
            <span style="color:var(--ink-muted);">Step into the illustrated architectural elevation of High Street as it looked in ${{y}}.</span>
          </div>
          <a class="mc-cta-btn" href="./walk.html#year=${{y}}">Walk Down High Street in ${{y}} →</a>
        </div>
      `;
      const dlBtn = document.getElementById('dl-memory-png');
      if (dlBtn) dlBtn.addEventListener('click', downloadMemoryPostcard);
    }}

    function downloadMemoryPostcard() {{
      if (!lastMemState) return;
      const st = lastMemState;
      const c = document.createElement('canvas');
      c.width = 1200;
      c.height = 630;
      const ctx = c.getContext('2d');

      ctx.fillStyle = '#F5EFE1';
      ctx.fillRect(0, 0, 1200, 630);
      ctx.strokeStyle = '#3A3126';
      ctx.lineWidth = 3;
      ctx.strokeRect(18, 18, 1164, 594);
      ctx.strokeStyle = 'rgba(58,49,38,0.28)';
      ctx.lineWidth = 1;
      ctx.strokeRect(26, 26, 1148, 578);
      ctx.fillStyle = '#7C1F16';
      ctx.fillRect(48, 48, 10, 534);

      ctx.fillStyle = '#7C1F16';
      ctx.font = '800 16px "Plus Jakarta Sans", sans-serif';
      ctx.fillText('NEWPORT CORNUCOPIA · HIGH STREET MEMORY CARD', 80, 78);

      ctx.fillStyle = '#1D1914';
      ctx.font = '900 54px "Playfair Display", Georgia, serif';
      ctx.fillText(`Newport High Street in ${{st.y}}`, 80, 140);

      ctx.fillStyle = '#5A4E3F';
      ctx.font = 'italic 21px "Libre Baskerville", Georgia, serif';
      ctx.fillText(`${{st.era}} · ${{st.activePlots}} active frontages · ${{st.vacPct}}% vacancy`, 80, 178);

      ctx.strokeStyle = 'rgba(58,49,38,0.25)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(80, 200);
      ctx.lineTo(1140, 200);
      ctx.stroke();

      // Left column: Arrived & Departed
      ctx.fillStyle = '#1B5742';
      ctx.font = '800 14px "JetBrains Mono", monospace';
      ctx.fillText(`OPENED IN ${{st.y}} (${{st.totalArr}} RECORDED):`, 80, 236);
      (st.arrivals.length ? st.arrivals.slice(0, 3) : [{{ addr: '—', occ: 'No new openings recorded' }}]).forEach((item, idx) => {{
        const yy = 270 + idx * 34;
        ctx.fillStyle = '#9A7432';
        ctx.font = '700 15px "JetBrains Mono", monospace';
        ctx.fillText(item.addr, 80, yy);
        ctx.fillStyle = '#1D1914';
        ctx.font = '700 17px "Plus Jakarta Sans", sans-serif';
        ctx.fillText(item.occ.length > 36 ? item.occ.slice(0, 34) + '…' : item.occ, 160, yy);
      }});

      ctx.fillStyle = '#7C1F16';
      ctx.font = '800 14px "JetBrains Mono", monospace';
      ctx.fillText(`FINAL YEAR IN ${{st.y}} (${{st.totalDep}} RECORDED):`, 80, 396);
      (st.departures.length ? st.departures.slice(0, 3) : [{{ addr: '—', occ: 'No departures recorded' }}]).forEach((item, idx) => {{
        const yy = 430 + idx * 34;
        ctx.fillStyle = '#9A7432';
        ctx.font = '700 15px "JetBrains Mono", monospace';
        ctx.fillText(item.addr, 80, yy);
        ctx.fillStyle = '#1D1914';
        ctx.font = '700 17px "Plus Jakarta Sans", sans-serif';
        ctx.fillText(item.occ.length > 36 ? item.occ.slice(0, 34) + '…' : item.occ, 160, yy);
      }});

      // Right column: Top Trades + Year vs 2026
      ctx.fillStyle = '#FAF6EC';
      ctx.fillRect(670, 220, 470, 140);
      ctx.strokeStyle = 'rgba(58,49,38,0.25)';
      ctx.strokeRect(670, 220, 470, 140);
      ctx.fillStyle = '#7C1F16';
      ctx.font = '800 13px "JetBrains Mono", monospace';
      ctx.fillText(`TOP TRADES IN ${{st.y}}`, 692, 248);
      st.topSectors.forEach(([s, cnt], idx) => {{
        const yy = 282 + idx * 30;
        ctx.fillStyle = SECTOR_COLORS[s] || '#1B5742';
        ctx.fillRect(692, yy - 13, 14, 14);
        ctx.fillStyle = '#1D1914';
        ctx.font = '700 15px "Plus Jakarta Sans", sans-serif';
        ctx.fillText(`${{s}} (${{cnt}})`, 716, yy);
      }});

      ctx.fillStyle = '#FAF6EC';
      ctx.fillRect(670, 378, 470, 146);
      ctx.strokeStyle = 'rgba(58,49,38,0.25)';
      ctx.strokeRect(670, 378, 470, 146);
      ctx.fillStyle = '#9A7432';
      ctx.fillRect(670, 378, 6, 146);
      ctx.fillStyle = '#7C1F16';
      ctx.font = '800 13px "JetBrains Mono", monospace';
      ctx.fillText(`${{st.y}} VS. TODAY (2026)`, 692, 406);
      const rows = [
        ['Active frontages:', `${{st.activePlots}} → ${{st.active26}}`, '#1D1914'],
        ['Clothes & shoe shops:', `${{st.appY}} → ${{st.app26}}`, '#7C1F16'],
        ['Pubs, music & dining:', `${{st.hospY}} → ${{st.hosp26}}`, '#1B5742'],
        ['Vacant shopfronts:', `${{st.vac}} (${{st.vacPct}}%) → ${{st.vac26}} (${{st.vacPct26}}%)`, '#1D1914']
      ];
      rows.forEach(([lbl, val, col], idx) => {{
        const yy = 436 + idx * 26;
        ctx.fillStyle = '#5A4E3F';
        ctx.font = '600 15px "Plus Jakarta Sans", sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText(lbl, 692, yy);
        ctx.fillStyle = col;
        ctx.font = '700 15px "JetBrains Mono", monospace';
        ctx.textAlign = 'right';
        ctx.fillText(val, 1122, yy);
      }});
      ctx.textAlign = 'left';

      ctx.strokeStyle = 'rgba(58,49,38,0.25)';
      ctx.beginPath();
      ctx.moveTo(80, 548);
      ctx.lineTo(1140, 548);
      ctx.stroke();
      ctx.fillStyle = '#1D1914';
      ctx.font = '700 16px "Plus Jakarta Sans", sans-serif';
      ctx.fillText('The Changing Soul of Newport High Street (1744–2026)', 80, 580);
      ctx.fillStyle = '#7C1F16';
      ctx.font = '700 16px "JetBrains Mono", monospace';
      ctx.textAlign = 'right';
      ctx.fillText('hs.newportcornucopia.co.uk', 1140, 580);

      const a = document.createElement('a');
      a.download = `newport-high-street-${{st.y}}.png`;
      a.href = c.toDataURL('image/png');
      a.click();
    }}

    if (memYearInput && genMemBtn) {{
      genMemBtn.addEventListener('click', () => renderMemoryCard(memYearInput.value));
      memYearInput.addEventListener('keydown', e => {{
        if (e.key === 'Enter') renderMemoryCard(memYearInput.value);
      }});
      renderMemoryCard(1975);
    }}

    // Back to Top floating square button
    const topBtn = document.getElementById('back-to-top');
    if (topBtn) {{
      window.addEventListener('scroll', () => {{
        topBtn.classList.toggle('is-visible', window.scrollY > 420);
      }}, {{ passive: true }});
      topBtn.addEventListener('click', () => {{
        window.scrollTo({{ top: 0, behavior: 'smooth' }});
      }});
    }}
  </script>
</body>
</html>
"""
    WEB_OUT.parent.mkdir(parents=True, exist_ok=True)
    WEB_OUT.write_text(html_content, encoding="utf-8")
    print(f"✔ Built unified interactive report at {WEB_OUT} ({len(html_content):,} bytes)")


if __name__ == "__main__":
    main()
