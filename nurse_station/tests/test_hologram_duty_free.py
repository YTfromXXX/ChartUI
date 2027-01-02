import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("hd", NS / "deck/hologram_duty_free.py")
hd = importlib.util.module_from_spec(sp)
sp.loader.exec_module(hd)
HTML = (NS / "play/hologram_duty_free.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/hologram_duty_free.json").read_text(encoding="utf-8"))


def lum(h):
    ch = []
    for i in (1, 3, 5):
        v = int(h[i:i + 2], 16) / 255
        ch.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def ratio(a, b):
    hi, lo = max(lum(a), lum(b)), min(lum(a), lum(b))
    return (hi + 0.05) / (lo + 0.05)


def test_reproducible_tight_and_nothing_is_sent_or_stored():
    assert HTML == hd.html() and J == json.loads(json.dumps(hd.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "connect-src" not in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "setInterval" not in js and "requestAnimationFrame" not in js and "localStorage" not in js and "fetch(" not in js and "XMLHttpRequest" not in js
    assert "https://" not in HTML and "<a " not in HTML and "<img" not in HTML and "<form" not in HTML


def test_it_is_a_game_market_with_no_money_no_brands_no_real_tax_procedure():
    blob = json.dumps(J, ensure_ascii=False) + HTML
    for bad in ("円", "￥", "¥", "USD", "クレジット", "決済", "カード番号", "住所", "電話", "メール", "送料", "在庫", "税込", "税率", "免税手続", "パスポート", "Mintvell", "ミントベル", "SUNCALL", "CHANEL", "Louis", "Gucci", "Apple", "Amazon"):
        assert bad not in blob, bad
    assert not re.search(r"\$\s?\d", blob)                                                                    # no dollar amount (a lone $ appears in the shared code's regular expression)
    assert "お金でも、本当の 注文でも ありません" in HTML and "助言では ありません" in HTML and "公式の あんない" in HTML
    assert J["brief"]["market"].startswith("in-game only") and "no real brand, money, payment, order or tax procedure" in J["brief"]["market"]
    assert "not advice" in J["brief"]["duty_free_note"]


def test_event_prices_and_the_cart_arithmetic():
    assert len(hd.ITEMS) == 12 and len({i[0] for i in hd.ITEMS}) == 12 and {i[2] for i in hd.ITEMS} == set(hd.CATEGORIES)
    blue = [i for i in hd.ITEMS if i[4]]
    assert len(blue) == 5 and all(hd.price(i, True) == max(1, i[3] - 1) and hd.price(i, False) == i[3] for i in blue)
    assert all(hd.price(i, True) == i[3] for i in hd.ITEMS if not i[4]) and min(hd.price(i, True) for i in hd.ITEMS) >= 1       # the event never makes a good free
    assert hd.total({"handkerchief": 3, "glass": 1, "dice": 2}) == 17 and hd.total({"handkerchief": 3, "glass": 1, "dice": 2}, False) == 21
    assert hd.START_POINTS == 30 and hd.MAX_QTY == 3


def test_the_look_is_readable_and_original():
    c = J["colours"]
    for fg, bg in ((c["text"], c["bg"]), (c["text"], c["panel"]), (c["muted"], c["panel"]), (c["on"], c["accent"]), (c["accent"], c["panel"]), (c["text"], "#0b1d3f"), (c["muted"], "#0b1d3f")):
        assert ratio(fg, bg) >= 4.5, (fg, bg, round(ratio(fg, bg), 2))
    assert "gl_FragColor" in hd.FRAG and "one GPU context" in J["shader"]["kind"]
    assert "Calla" in J["brief"]["blue_fairy"] and "no sentence is copied" in J["brief"]["source_note"] and "unverified" in J["brief"]["source_note"]
    for bad in ("西加奈子", "通天閣", "サラバ", "Nishi", "貴子"):
        assert bad not in HTML and bad not in json.dumps(J, ensure_ascii=False), bad                        # the author's and the works' names are not used


def test_in_a_real_browser_the_sky_the_market_and_the_event_work():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_hologram_duty_free.js"), str(NS / "play/hologram_duty_free.html")], env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["canvas"] == 1 and o["sky1"] > 0 and o["sky1"] != o["sky2"] and o["gates"] == 3 and o["shiftRows"] == 3            # the sky is drawn and the slider changes it
    assert o["items"] == 12 and o["blueTags"] == 5
    assert o["hkEvent"] == "おみやげ / 2 点(イベント) / かごに 0 こ" and o["hkNormal"] == "おみやげ / 3 点 / かごに 0 こ" and o["hkEventAgain"] == o["hkEvent"]
    assert o["fourthDisabled"] is True
    cart = {"handkerchief": 3, "glass": 1, "dice": 2}
    assert o["total1"] == "かごの ごうけい: %d 点" % hd.total(cart) and "おかいもの できたよ" in o["buyMsg"] and o["points1"] == "もっている ポイント: %d" % (30 - hd.total(cart))
    assert o["owned"] == "もちもの: そらいろの ハンカチ × 3、あおい ガラスの たま × 1、さいころ(6 つ セット) × 2" and o["cartAfter"] == "かごの ごうけい: 0 点"
    left = 30 - hd.total(cart)
    assert o["total2"] == "かごの ごうけい: %d 点" % hd.total({"starmap": 3}) and hd.total({"starmap": 3}) > left
    assert "たりない" in o["shortMsg"] and o["pointsUnchanged"] == o["points1"]                                                  # too much: nothing is bought and nothing is lost
    assert hd.total({"starmap": 2}) <= left and o["points2"] == "もっている ポイント: %d" % (left - hd.total({"starmap": 2})) and "からっぽ" in o["emptyMsg"]
    assert o["filtered"] == 4 and o["reset"] == "もっている ポイント: 30"
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []                              # 60+ redraws, no GPU-context warning


def test_paper_records_the_hologram_market():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("hologram_duty_free", "めんぜい ラウンジ", "GemBlue", "疑わしい", "おみやげポイント"))
