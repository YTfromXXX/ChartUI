#!/usr/bin/env python3
"""The door-hanger sign for every REST panel: a drawing of a sign hung on a door knob that says 'resting, please leave me alone'. Original, drawn in code; no person and no fairy is drawn.
Shared by the pages (alto/treble/bass lessons, the children's page, ERA's solitaire and play, the tarot-back gallery): each page adds SYMBOL to its defs, CSS to its style and JS_FN to its script, and shows the sign above the rest message. The pages stay static, offline, without timers or storage."""
import re

LABEL = "ドアノブに掛けた札:やすみ中、そっとしておいてね"
LINES = (("やすみ中", 38), ("そっと", 30), ("しておいてね", 26))
DOOR, PANEL, KNOB, PLATE, TAG, INK = "#cdbfae", "#c2b39f", "#e9e1d2", "#d8cdb9", "#f6f1e6", "#3b3128"

_GRAIN = "".join('<line x1="%d" y1="20" x2="%d" y2="340" stroke="%s" stroke-opacity="0.10" stroke-width="2"/>' % (x, x, INK) for x in (46, 88, 134, 176, 220))
_FONT = "Hiragino Maru Gothic ProN, Hiragino Sans, Yu Gothic, sans-serif"
_TEMPLATE = (
    '<symbol id="door-hanger" viewBox="0 0 260 360">'
    '<rect width="260" height="360" rx="10" fill="%(door)s"/>'
    '<rect x="14" y="14" width="232" height="332" rx="6" fill="%(panel)s" stroke="%(ink)s" stroke-opacity="0.25" stroke-width="2"/>'
    '%(grain)s'
    '<circle cx="196" cy="112" r="50" fill="%(plate)s" stroke="%(ink)s" stroke-opacity="0.4" stroke-width="2"/>'
    '<path fill-rule="evenodd" fill="%(tag)s" stroke="%(ink)s" stroke-width="3" d="M42,70 h164 a18,18 0 0 1 18,18 v214 a18,18 0 0 1 -18,18 h-164 a18,18 0 0 1 -18,-18 v-214 a18,18 0 0 1 18,-18 z M154,112 a42,42 0 1 0 84,0 a42,42 0 1 0 -84,0 z"/>'
    '<circle cx="196" cy="112" r="34" fill="%(knob)s" stroke="%(ink)s" stroke-width="3"/><ellipse cx="186" cy="100" rx="11" ry="7" fill="#ffffff" fill-opacity="0.7"/>'
    '<text x="112" y="192" text-anchor="middle" font-family="%(font)s" font-size="38" font-weight="bold" fill="%(ink)s">やすみ中</text>'
    '<text x="112" y="240" text-anchor="middle" font-family="%(font)s" font-size="30" fill="%(ink)s">そっと</text>'
    '<text x="112" y="280" text-anchor="middle" font-family="%(font)s" font-size="26" fill="%(ink)s">しておいてね</text>'
    '<text x="150" y="310" font-family="%(font)s" font-size="24" fill="%(ink)s" fill-opacity="0.55">z z z</text>'
    '</symbol>')
SYMBOL = _TEMPLATE % {"door": DOOR, "panel": PANEL, "knob": KNOB, "plate": PLATE, "tag": TAG, "ink": INK, "grain": _GRAIN, "font": _FONT}
assert "%(" not in SYMBOL                                                           # every placeholder was replaced

DEFS_SVG = '<svg width="0" height="0" aria-hidden="true" focusable="false"><defs>%s</defs></svg>' % SYMBOL
CSS = ".door{display:block;width:190px;max-width:70%;height:auto;margin:0 auto 12px}"
JS_FN = ('function doorHanger(){var n="http://www.w3.org/2000/svg",s=document.createElementNS(n,"svg");s.setAttribute("viewBox","0 0 260 360");s.setAttribute("class","door");s.setAttribute("role","img");'
         's.setAttribute("aria-label","%s");var u=document.createElementNS(n,"use");u.setAttribute("href","#door-hanger");s.appendChild(u);return s}\n' % LABEL)
