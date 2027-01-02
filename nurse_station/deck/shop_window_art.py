#!/usr/bin/env python3
"""An ORIGINAL picture drawn in code: a night hill seen through the shop window; a telescope, a faceless observer seen from behind, a faceless watcher behind them. Writes play/shop_window_art.svg (deterministic) and renders play/shop_window_art.png (1400 x 900) with the pre-installed browser. No photo, no third-party picture, no likeness.

  python deck/shop_window_art.py"""
import math
import os
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent.parent


def svg():
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 900" width="1400" height="900">',
         '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0e2b"/><stop offset="0.6" stop-color="#2b2150"/><stop offset="1" stop-color="#6b3a5a"/></linearGradient><radialGradient id="glow"><stop offset="0" stop-color="#f3ead0" stop-opacity="0.5"/><stop offset="1" stop-color="#f3ead0" stop-opacity="0"/></radialGradient></defs>',
         '<rect width="1400" height="900" fill="url(#sky)"/>']
    for i in range(110):
        x, y = (i * 173 + 40) % 1400, (i * 97 + 25) % 560
        o.append('<circle cx="%d" cy="%d" r="%.1f" fill="#fff6d8" opacity="%.2f"/>' % (x, y, 1 + (i % 3) * 0.8, 0.35 + (i % 5) * 0.12))
    o.append('<circle cx="900" cy="190" r="150" fill="url(#glow)"/><circle cx="900" cy="190" r="64" fill="#f3ead0"/><circle cx="878" cy="176" r="10" fill="#d9cfae" opacity="0.6"/><circle cx="922" cy="208" r="14" fill="#d9cfae" opacity="0.5"/>')
    o.append('<path d="M0 660 Q300 540 660 620 T1400 590 L1400 900 L0 900 Z" fill="#141c30"/><path d="M0 760 Q400 680 800 740 T1400 720 L1400 900 L0 900 Z" fill="#1c2742"/>')
    # telescope on the crest: tube, tripod
    o.append('<line x1="720" y1="585" x2="690" y2="668" stroke="#8a6a4a" stroke-width="6" stroke-linecap="round"/><line x1="720" y1="585" x2="728" y2="672" stroke="#8a6a4a" stroke-width="6" stroke-linecap="round"/><line x1="720" y1="585" x2="770" y2="664" stroke="#8a6a4a" stroke-width="6" stroke-linecap="round"/>')
    o.append('<line x1="700" y1="596" x2="870" y2="498" stroke="#a9835a" stroke-width="22" stroke-linecap="round"/><line x1="850" y1="510" x2="880" y2="492" stroke="#d9a441" stroke-width="26" stroke-linecap="round"/>')
    # observer (back) and watcher (back)
    o.append('<circle cx="672" cy="560" r="24" fill="#241a2b"/><rect x="644" y="578" width="58" height="104" rx="24" fill="#241a2b"/>')
    o.append('<circle cx="560" cy="604" r="17" fill="#7b2118"/><rect x="540" y="620" width="42" height="74" rx="18" fill="#7b2118"/>')
    # the window frame, mullions, sill
    o.append('<path fill-rule="evenodd" fill="#3b2a20" d="M0 0H1400V900H0Z M90 70H1310V820H90Z"/><rect x="1051" y="70" width="18" height="750" fill="#3b2a20"/><rect x="90" y="441" width="1220" height="18" fill="#3b2a20"/>')
    o.append('<rect x="0" y="820" width="1400" height="80" fill="#5a4032"/>')
    for k, cx in enumerate((420, 1160)):
        o.append('<circle cx="%d" cy="800" r="26" fill="#3b6d3b"/><circle cx="%d" cy="782" r="18" fill="#4f8a4f"/>' % (cx, cx + 10))
    o.append('<polygon points="120,90 420,90 250,810 120,810" fill="#ffffff" opacity="0.05"/><polygon points="980,90 1180,90 1060,810 940,810" fill="#ffffff" opacity="0.04"/>')
    # curtains
    o.append('<path d="M0 0L300 0Q190 320 250 900L0 900Z" fill="#7b2118"/><path d="M1400 0L1100 0Q1210 320 1150 900L1400 900Z" fill="#7b2118"/>')
    for k in range(4):
        o.append('<path d="M%d 0Q%d 330 %d 900" fill="none" stroke="#4d130d" stroke-width="4"/><path d="M%d 0Q%d 330 %d 900" fill="none" stroke="#4d130d" stroke-width="4"/>' % (40 + k * 60, 30 + k * 40, 20 + k * 50, 1360 - k * 60, 1370 - k * 40, 1380 - k * 50))
    o.append('<rect x="0" y="0" width="1400" height="46" fill="#4d130d"/>')
    o.append('</svg>')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    (HERE / "play/shop_window_art.svg").write_text(svg(), encoding="utf-8")
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:900}});"
          "await p.goto('file://%s');await p.screenshot({path:'%s'});await b.close();})()") % (HERE / "play/shop_window_art.svg", HERE / "play/shop_window_art.png")
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["node", "-e", js], check=True, env=dict(os.environ, NODE_PATH=root))
    print("wrote play/shop_window_art.svg and .png")
