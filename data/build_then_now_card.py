#!/usr/bin/env python3
"""
Builds a crisp, understated broadsheet-style Then & Now Facebook image
combining the real archival South Wales Argus photo and the original
December 2026 Le Pub dusk photograph (zero AI imagery).
"""

import subprocess
from pathlib import Path

BASE_DIR = Path("/Users/robgale/Documents/Newport High Street Report")
HTML_TMP = BASE_DIR / "social" / "_then_now_tmp.html"
OUT_PNG = BASE_DIR / "social" / "then_and_now_argus_lepub.png"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

THEN_IMG = (BASE_DIR / "media" / "photos" / "south_wales_argus_vans.jpg").resolve().as_uri()
NOW_IMG = (BASE_DIR / "media" / "photos" / "le_pub_nos14_15_modern.jpg").resolve().as_uri()

W, H = 1200, 720

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@600;700&family=Libre+Baskerville:ital@0;1&family=Playfair+Display:wght@800;900&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: {W}px;
      height: {H}px;
      overflow: hidden;
      background: #f5efe1;
      color: #1d1914;
      font-family: 'Plus Jakarta Sans', sans-serif;
    }}
    .frame {{
      width: {W}px;
      height: {H}px;
      padding: 18px;
      background: #f5efe1;
      position: relative;
    }}
    .inner {{
      width: 100%;
      height: 100%;
      border: 2px solid #3a3126;
      padding: 26px 32px 22px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      position: relative;
    }}
    .inner::before {{
      content: "";
      position: absolute;
      inset: 5px;
      border: 1px solid rgba(58, 49, 38, 0.25);
      pointer-events: none;
    }}
    .header {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      border-bottom: 1.5px solid #3a3126;
      padding-bottom: 12px;
    }}
    .kicker {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #7c1f16;
    }}
    .title {{
      font-family: 'Playfair Display', Georgia, serif;
      font-size: 38px;
      font-weight: 900;
      line-height: 1.08;
      margin-top: 6px;
      color: #1d1914;
    }}
    .sub {{
      font-family: 'Libre Baskerville', Georgia, serif;
      font-style: italic;
      font-size: 14px;
      color: #5a4e3f;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      margin: 18px 0 14px;
    }}
    .card {{
      background: #faf6ec;
      border: 1px solid rgba(58, 49, 38, 0.28);
      padding: 8px 8px 10px;
    }}
    .photo-wrap {{
      width: 100%;
      aspect-ratio: 4 / 3;
      overflow: hidden;
      border: 1px solid rgba(58, 49, 38, 0.2);
      background: #1d1914;
    }}
    .photo-wrap img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .cap {{
      margin-top: 9px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      font-size: 13px;
    }}
    .cap-tag {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: #7c1f16;
      text-transform: uppercase;
    }}
    .cap-name {{
      font-weight: 700;
      color: #1d1914;
    }}
    .footer {{
      border-top: 1px solid rgba(58, 49, 38, 0.28);
      padding-top: 10px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 14px;
    }}
    .footer-left {{
      font-weight: 700;
      color: #1d1914;
    }}
    .footer-url {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 13px;
      font-weight: 700;
      color: #7c1f16;
    }}
  </style>
</head>
<body>
  <div class="frame">
    <div class="inner">
      <div class="header">
        <div>
          <div class="kicker">Newport Cornucopia · Nos.14–15 High Street</div>
          <div class="title">Then &amp; Now: From Press Row to Live Music</div>
        </div>
        <div class="sub">114 properties · 1744–2026</div>
      </div>
      <div class="grid">
        <div class="card">
          <div class="photo-wrap">
            <img src="{THEN_IMG}" alt="South Wales Argus vans on High Street">
          </div>
          <div class="cap">
            <span class="cap-tag">Then · Press Row</span>
            <span class="cap-name">South Wales Argus &amp; Evans Shoes</span>
          </div>
        </div>
        <div class="card">
          <div class="photo-wrap">
            <img src="{NOW_IMG}" alt="Le Pub at dusk on High Street, December 2026">
          </div>
          <div class="cap">
            <span class="cap-tag">Now · Dec 2026</span>
            <span class="cap-name">Le Pub (Live Music Venue)</span>
          </div>
        </div>
      </div>
      <div class="footer">
        <span class="footer-left">The Changing Soul of Newport High Street (1744–2026)</span>
        <span class="footer-url">hs.newportcornucopia.co.uk</span>
      </div>
    </div>
  </div>
</body>
</html>
"""

HTML_TMP.write_text(html, encoding="utf-8")
subprocess.run(
    [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--window-size={W},{H}",
        "--force-device-scale-factor=2",
        f"--screenshot={OUT_PNG}",
        HTML_TMP.resolve().as_uri(),
    ],
    check=True,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
HTML_TMP.unlink(missing_ok=True)
print(f"✔ Generated {OUT_PNG} ({W*2}×{H*2}px)")
