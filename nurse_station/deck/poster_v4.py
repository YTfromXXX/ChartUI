#!/usr/bin/env python3
"""Poster plan 4: the plan for a spin design (snake [+ABCD] and tree [-ABCD]: eight two-level spins, 2**8 = 256 configurations), sixteen 12-qubit 'memory cards' that are REALLY simulated here on a classical machine (a tiny pure-Python state-vector simulator, 4096 amplitudes), and an honest roadmap that shows what is done and what is not (a 750+ qubit circuit is a layout plan only: 64 cards x 12 = 768 qubits; no hardware, not run, impossible to simulate classically).
Builds play/poster_v4.html; checks play/poster_v4.json, recomputing all sixteen cards. Deterministic; standard library only.

  python deck/poster_v4.py"""
import base64
import cmath
import hashlib
import importlib.util
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("poster_v2", HERE / "deck/poster_v2.py")
v2 = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(v2)
LETTERS = "ABCD"
N_QUBITS = 12
CSS = "body{margin:0;background:#f4efe6;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}h1{font-size:18px}h2{font-size:15px;margin:14px 0 4px}.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;max-width:480px}svg{max-width:96vw;height:auto;border-radius:10px}table{border-collapse:collapse;font-size:13px;max-width:480px}td,th{border:1px solid #b9a98f;padding:3px 6px}p,li{font-size:14px;max-width:480px}.rest{font-size:13px}"


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


# ---- a tiny state-vector simulator (qubit k is bit k of the basis index) ----
def zero_state(n):
    s = [0j] * (1 << n)
    s[0] = 1 + 0j
    return s


def apply_x(s, q):
    m = 1 << q
    return [s[i ^ m] for i in range(len(s))]


def apply_h(s, q):
    m, r = 1 << q, 1 / math.sqrt(2)
    out = [0j] * len(s)
    for i in range(len(s)):
        j = i ^ m
        out[i] = (s[i] + s[j]) * r if not i & m else (s[j] - s[i]) * r
    return out


def apply_rzz(s, q1, q2, theta):
    out = list(s)
    for i in range(len(s)):
        z = (1 if not i >> q1 & 1 else -1) * (1 if not i >> q2 & 1 else -1)
        out[i] = s[i] * cmath.exp(-0.5j * theta * z)
    return out


def card_state(card_id):
    """Card c (0..15): qubits 0-3 snake A-D (+), 4-7 tree A-D (-), 8-11 the card number. H, a ZZ phase on each (snake X, tree X) pair, H again."""
    s = zero_state(N_QUBITS)
    for b in range(4):
        if card_id >> b & 1:
            s = apply_x(s, 8 + b)
    for q in range(8):
        s = apply_h(s, q)
    for k in range(4):
        s = apply_rzz(s, k, 4 + k, (k + 1) * (card_id + 1) * math.pi / 32)
    for q in range(8):
        s = apply_h(s, q)
    return s


def card_summary(card_id):
    s = card_state(card_id)
    probs = [abs(a) ** 2 for a in s]
    top = sorted(range(len(probs)), key=lambda i: (-probs[i], i))[:3]
    return {"card": card_id, "norm": round(sum(probs), 9), "top3": [{"spins_snake_ABCD_tree_ABCD": format(i & 255, "08b")[::-1], "p": round(probs[i], 6)} for i in top], "card_number_read_back": (top[0] >> 8)}


def poster_svg():
    o = ['<defs><linearGradient id="holo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7fe0ff" stop-opacity="0.0"/><stop offset="0.5" stop-color="#e9a8ff" stop-opacity="0.55"/><stop offset="1" stop-color="#ffe98a" stop-opacity="0.0"/></linearGradient></defs>', '<rect width="480" height="700" fill="#f4efe6"/>']
    for j in range(29):
        for i in range(20):
            o.append('<rect x="%d" y="%d" width="24" height="24" fill="hsl(%d,%d%%,%d%%)"/>' % (i * 24, j * 24, (i * 37 + j * 53) % 360, 40 + (i * j) % 30, 84 + (i + j) % 8))
    o.append('<path d="%s" stroke="#5b5570" stroke-width="1.2" opacity="0.5" fill="none"/>' % ("".join("M%d 0V700" % (i * 24) for i in range(21)) + "".join("M0 %dH480" % (j * 24) for j in range(30))))
    for k in range(4):                                                                                       # holographic light bands
        o.append('<polygon points="%d,0 %d,0 %d,440 %d,440" fill="url(#holo)"/>' % (40 + k * 110, 110 + k * 110, 20 + k * 110, 400 + k * 110 - 30))
    o.append('<g transform="translate(240 110) scale(1.05)">%s</g>' % v2.eye_gadget())
    for r in range(5):                                                                                       # snake column (+): scales
        for c in range(3):
            x, y = 40 + c * 34 + (r % 2) * 17, 236 + r * 24
            o.append('<path d="M%d %d a17 17 0 0 1 34 0" fill="hsl(%d,45%%,40%%)" stroke="#f4efe6" stroke-width="1.5"/>' % (x - 17, y, 150 + c * 20))
    o.append('<text x="80" y="196" text-anchor="middle" font-size="17" font-weight="bold" fill="#2b2350">蛇 +ABCD</text>')
    o.append('<text x="400" y="196" text-anchor="middle" font-size="17" font-weight="bold" fill="#2b2350">木 −ABCD</text>')
    o.append('<path d="M400 340 L400 220 M400 290 L370 262 M400 270 L432 244 M400 316 L436 290 M400 250 L372 230" stroke="#3b6d3b" stroke-width="5" stroke-linecap="round" fill="none"/>')   # tree column (-)
    for k, ch in enumerate(LETTERS):                                                                          # eight spins as a ladder of pairs
        y = 218 + k * 34
        o.append('<circle cx="190" cy="%d" r="11" fill="hsl(170,45%%,40%%)"/><circle cx="290" cy="%d" r="11" fill="#3b6d3b"/><line x1="201" y1="%d" x2="279" y2="%d" stroke="#2b2350" stroke-width="2"/><text x="240" y="%d" text-anchor="middle" font-size="15" font-weight="bold" fill="#2b2350">%s</text>' % (y, y, y, y, y - 6, ch))
    o.append('<text x="240" y="376" text-anchor="middle" font-size="15" fill="#2b2350">2の8乗 = 256 通り(BMI-256 の読み方の案)</text>')
    for r in range(3):                                                                                        # a 12-qubit card: 4 x 3 dots
        pass
    o.append('<g transform="translate(60 400)"><rect width="110" height="82" rx="8" fill="#1e1b2e"/>')
    for i in range(12):
        o.append('<circle cx="%d" cy="%d" r="7" fill="%s"/>' % (20 + (i % 4) * 24, 22 + (i // 4) * 24, v2.ACCENT if i >= 8 else "#7fe0ff"))
    o.append('</g><text x="115" y="506" text-anchor="middle" font-size="12" fill="#2b2350">12量子ビットのカード</text><text x="115" y="521" text-anchor="middle" font-size="12" fill="#2b2350">(模擬済み)</text>')
    o.append('<g transform="translate(250 400)">')
    for r in range(8):
        for c in range(8):
            o.append('<rect x="%d" y="%d" width="11" height="11" fill="#1e1b2e" opacity="%s"/>' % (c * 13, r * 13, "0.25" if (r * 8 + c) % 3 else "0.7"))
    o.append('</g><text x="302" y="516" text-anchor="middle" font-size="12" fill="#2b2350">64枚 × 12 = 768</text><text x="302" y="531" text-anchor="middle" font-size="12" fill="#2b2350">(配置の計画だけ)</text>')
    o.append('<mask id="cut"><rect x="0" y="585" width="480" height="70" fill="#ffffff"/><text x="240" y="642" text-anchor="middle" font-size="52" font-family="serif" fill="#000000">Sonnet Browser</text></mask><rect x="0" y="585" width="480" height="70" fill="#1e1b2e" mask="url(#cut)"/>')
    o.append('<text x="240" y="682" text-anchor="middle" font-size="15" font-weight="bold" fill="#2b2350">できたことと、まだのこと(計画・デモ)</text>')
    return "".join(o)


def build_html(s):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    road = "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (r["item"], r["status"], r["note"]) for r in s["roadmap"])
    cards = "".join("<tr><td>%d</td><td>%s</td><td>%s</td></tr>" % (c["card"], c["top3"][0]["spins_snake_ABCD_tree_ABCD"], c["top3"][0]["p"]) for c in s["cards"])
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s"><title>ポスター第4案(デモ)</title><style>%s</style></head>\n<body><h1>ポスター第4案(デモ)</h1>'
            '<p class="demo">これはデモです。絵はすべてコードで描いたオリジナルで、送られた画像は保存していません。量子の部分は、12量子ビットまでを、この環境の古典計算機で模擬しています。実機では動かしていません。</p>'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 700" width="480" height="700" role="img" aria-label="poster plan 4, code-drawn"><title>poster plan 4 (code-drawn, original)</title>%s</svg>'
            '<h2>できたことと、まだのこと</h2><table><tr><th>項目</th><th>状態</th><th>ひとこと</th></tr>%s</table>'
            '<h2>12量子ビットのカード16枚(模擬の結果・いちばん確率の高い結果)</h2><table><tr><th>カード</th><th>スピン(蛇ABCD 木ABCD)</th><th>確率</th></tr>%s</table>'
            '<p class="rest">休んでもかまいません。</p></body></html>\n') % (csp, CSS, poster_svg(), road, cards)


EXPECTED_ROADMAP = [("設計の文章(このポスター)", "済み(デモ)"), ("スピン8個の256通りの数え上げ", "済み(計算で確認)"), ("12量子ビットのカード16枚の、古典計算機での模擬", "済み(計算で確認)"), ("BMI-256 の意味づけ", "未定(あなたが決める)"),
                    ("750量子ビット以上の回路設計", "計画のみ"), ("実機での実行", "未(私には実機へのアクセスがない)"), ("カードの配布・公開", "未(あなたが決める。私は公開しない)"), ("人体の形状の研究", "しない")]


def check(s, html):
    if s.get("format") != "poster-v4/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional poster-v4/1")
    for needle in ("FICTIONAL", "code-drawn", "not stored", "classical", "a plan", "no hardware", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    sp = s["spin_design"]
    if sp["spins"] != 8 or sp["configurations"] != 256 or sp["snake_sign"] != "+" or sp["tree_sign"] != "-" or sp["letters"] != LETTERS or sp["bmi_256_meaning"] != "undecided; one reading offered: 2**8 = 256 configurations of eight spins" or sp["medical_meaning"] is not False:
        raise ValueError("eight spins, 256 configurations, the meaning of BMI-256 undecided, no medical meaning")
    if [(r["item"], r["status"]) for r in s["roadmap"]] != EXPECTED_ROADMAP:
        raise ValueError("the roadmap must be honest about what is done and what is not")
    big = s["large_circuit_plan"]
    if big["qubits_target"] != 750 or big["cards"] != 64 or big["qubits_per_card"] != 12 or big["total_qubits"] != 768 or big["total_qubits"] < big["qubits_target"] or big["built"] is not False or big["run_on_hardware"] is not False or big["classical_simulation_possible"] is not False or big["hardware_access_of_claude"] is not False:
        raise ValueError("the 750+ qubit circuit is a layout plan only (64 x 12 = 768), not built, not run, not simulable classically")
    cards = s["cards"]
    if [c["card"] for c in cards] != list(range(16)):
        raise ValueError("sixteen cards")
    for c in cards:
        if card_summary(c["card"]) != c:
            raise ValueError("card %d does not match the simulation" % c["card"])
        if c["norm"] != 1.0 or c["card_number_read_back"] != c["card"]:
            raise ValueError("card %d: the state must be normalised and read back its own number" % c["card"])
    if sum(1 for i in range(256)) != sp["configurations"]:
        raise ValueError("256")
    img = s["owner_image"]
    if img["stored"] is not False or img["copied"] is not False or img["body_used"] is not False or img["features_used"] != ["蛇の鱗のような柄(コードで描いた模様として)"]:
        raise ValueError("the owner's image is neither stored nor copied; only the scale pattern is redrawn in code")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "催促", "お会計", "IBM", "@", "Monroe", "植村", "蜷川", "治る", "診断", "処方", "性的な"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "<script" in html or "<input" in html or "<image" in html or "href=" in html or "https://" in html or 'style="' in html:
        raise ValueError("style pinned by hash; no script, input, image, link or style attribute")
    if "<mask" not in html or "これはデモです" not in html or "実機では動かしていません" not in html or "休んでもかまいません" not in html or html.count("<tr>") < 25:
        raise ValueError("knockout, demo, not-on-hardware and rest lines; the tables")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/poster_v4.json").read_text(encoding="utf-8"))
    (HERE / "play/poster_v4.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/poster_v4.html")
