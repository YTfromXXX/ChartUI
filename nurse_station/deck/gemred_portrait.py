#!/usr/bin/env python3
"""An ORIGINAL bust portrait of gemRed drawn in code, from features READ IN WORDS (black-and-red hair with a bun and gold flecks, a pink fringe with a flower ornament, a grey left eye and a blue right eye, a small pink bow mark on the cheek, pointed ears, ruby-red crystal wings with gold veins, a navy high collar with gold scrolls and a red stone). Shoulders and up only, covered; no body, no skin below the neck. The owner's picture is not stored, copied or traced. Writes play/gemred_portrait.svg (deterministic) and renders play/gemred_portrait.png (900 x 1100).

  python deck/gemred_portrait.py"""
import os
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent.parent
SKIN, GOLD = "#f0d8c4", "#d9a441"


def wing(side):
    x = (lambda v: v) if side == "l" else (lambda v: 900 - v)
    o = ['<path d="M%d 640 C%d 580 %d 430 %d 250 C%d 260 %d 420 %d 580 Z" fill="#b3202a" stroke="%s" stroke-width="5"/>' % (x(390), x(200), x(60), x(70), x(250), x(380), x(410), GOLD)]
    for a, b, c, d in ((390, 600, 120, 300), (370, 560, 200, 330), (400, 590, 160, 430), (300, 500, 110, 290)):
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2.5" opacity="0.8"/>' % (x(a), b, x(c), d, GOLD))
    o.append('<path d="M%d 640 C%d 690 %d 780 %d 840 C%d 760 %d 700 %d 650 Z" fill="#8f1822" stroke="%s" stroke-width="4" opacity="0.9"/>' % (x(400), x(300), x(230), x(210), x(300), x(360), x(410), GOLD))
    return "".join(o)


def svg():
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1100" width="900" height="1100">', '<rect width="900" height="1100" fill="#f7eee9"/>', wing("l"), wing("r")]
    o.append('<ellipse cx="450" cy="470" rx="195" ry="232" fill="#14121c"/>')                                  # the back hair
    o.append('<circle cx="290" cy="225" r="82" fill="#14121c"/><path d="M215 225 Q290 150 365 225" fill="none" stroke="#c0392b" stroke-width="12"/><path d="M225 255 Q290 310 355 250" fill="none" stroke="#c0392b" stroke-width="12"/>')
    for i, (a, b) in enumerate(((250, 180), (300, 160), (340, 200), (260, 270), (330, 280), (230, 220))):
        o.append('<rect x="%d" y="%d" width="14" height="6" fill="%s" transform="rotate(%d %d %d)"/>' % (a, b, GOLD, i * 37, a, b))
    o.append('<ellipse cx="450" cy="520" rx="135" ry="170" fill="%s"/>' % SKIN)                                   # the face
    o.append('<polygon points="322,500 240,455 325,560" fill="%s"/><polygon points="578,500 660,455 575,560" fill="%s"/>' % (SKIN, SKIN))   # pointed ears
    o.append('<path d="M318 450 C335 330 565 330 582 450 L582 482 C520 436 380 436 318 482 Z" fill="#e0648a"/>')  # the pink fringe
    o.append('<path d="M316 448 L366 440 L352 660 L298 640 Z" fill="#14121c"/><path d="M326 470 L346 470 L338 640 L322 632 Z" fill="#d63c30"/>')   # the black side lock with a red streak
    o.append('<path d="M584 448 L540 444 L548 650 L604 628 Z" fill="#e0648a"/>')
    for i, (cx, cy, r, c) in enumerate(((612, 372, 30, "#e0648a"), (650, 430, 24, "#ffffff"), (586, 338, 26, "#8f1822"), (640, 350, 18, "#ffffff"))):
        o.append('<circle cx="%d" cy="%d" r="%d" fill="%s" stroke="#ffffff" stroke-width="2"/><circle cx="%d" cy="%d" r="%d" fill="%s" opacity="0.7"/>' % (cx, cy, r, c, cx, cy, r // 3, GOLD))
    o.append('<path d="M360 505 Q400 488 438 505" fill="none" stroke="#14121c" stroke-width="5"/><path d="M462 505 Q500 488 540 505" fill="none" stroke="#14121c" stroke-width="5"/>')   # brows
    o.append('<ellipse cx="400" cy="540" rx="32" ry="19" fill="#ffffff" stroke="#14121c" stroke-width="3"/><circle cx="400" cy="540" r="14" fill="#8a8f98"/><circle cx="400" cy="540" r="6" fill="#14121c"/>')     # left eye: grey
    o.append('<ellipse cx="500" cy="540" rx="32" ry="19" fill="#ffffff" stroke="#14121c" stroke-width="3"/><circle cx="500" cy="540" r="14" fill="#3b8fe0"/><circle cx="500" cy="540" r="6" fill="#14121c"/>')     # right eye: blue
    o.append('<path d="M368 528 Q400 512 432 528 M468 528 Q500 512 532 528" fill="none" stroke="#14121c" stroke-width="4"/>')
    o.append('<path d="M450 560 L442 600 L458 602" fill="none" stroke="#c9a088" stroke-width="3"/>')
    o.append('<circle cx="372" cy="600" r="24" fill="#f3a0a0" opacity="0.4"/><circle cx="530" cy="600" r="24" fill="#f3a0a0" opacity="0.4"/>')
    o.append('<polygon points="522,588 536,596 522,606" fill="#ff8fb8"/><polygon points="550,588 536,596 550,606" fill="#ff8fb8"/><circle cx="536" cy="597" r="4" fill="#ff5f9a"/>')   # the small bow mark
    o.append('<path d="M410 640 Q430 630 450 640 Q430 660 410 640 Z" fill="#14121c"/><path d="M450 640 Q470 630 490 640 Q470 660 450 640 Z" fill="#c0392b"/>')   # lips: one dark, one red
    o.append('<rect x="412" y="682" width="76" height="60" fill="%s"/>' % SKIN)
    o.append('<path d="M230 1100 L285 800 Q450 740 615 800 L670 1100 Z" fill="#7b2118"/><path d="M285 800 Q450 740 615 800" fill="none" stroke="%s" stroke-width="6"/>' % GOLD)   # the covered shoulders
    o.append('<path d="M372 716 L528 716 L548 830 Q450 870 352 830 Z" fill="#1f2a5a" stroke="%s" stroke-width="4"/>' % GOLD)   # the navy high collar
    for k in range(3):
        o.append('<path d="M%d 750 q20 -16 34 0 q14 16 30 0" fill="none" stroke="%s" stroke-width="3"/>' % (380 + 0 * k, GOLD) if k == 0 else '<path d="M%d %d q20 -16 34 0 q14 16 30 0" fill="none" stroke="%s" stroke-width="3"/>' % (380, 750 + k * 26, GOLD))
    o.append('<polygon points="450,846 432,880 450,916 468,880" fill="#d63c30" stroke="%s" stroke-width="3"/>' % GOLD)   # the red stone
    o.append('</svg>')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    (HERE / "play/gemred_portrait.svg").write_text(svg(), encoding="utf-8")
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:900,height:1100}});"
          "await p.goto('file://%s');await p.screenshot({path:'%s'});await b.close();})()") % (HERE / "play/gemred_portrait.svg", HERE / "play/gemred_portrait.png")
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["node", "-e", js], check=True, env=dict(os.environ, NODE_PATH=root))
    print("wrote play/gemred_portrait.svg and .png")
