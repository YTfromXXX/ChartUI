import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("fg", NS / "deck/first_games.py")
fg = importlib.util.module_from_spec(sp)
sp.loader.exec_module(fg)
HTML = (NS / "play/first_games.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/first_games.json").read_text(encoding="utf-8"))
SEED = 20270103


def test_files_are_reproducible_and_csp_is_tight():
    assert HTML == fg.html()
    assert J == json.loads(json.dumps(fg.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "media-src blob:" in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "setInterval" not in js and "localStorage" not in js and "fetch(" not in js and "XMLHttpRequest" not in js
    assert "https://" not in HTML and "<img" not in HTML and 'autoplay="' not in HTML and '"autoplay",' not in js and ".play(" not in js         # nothing starts by itself


def test_the_decision_keeps_both_games_open_to_everyone_and_music_local():
    assert J["music"] == {"autoplay": False, "bundled": False, "source": "a file the player chooses on their own device", "stored": False, "uploaded": False}
    assert set(J["games"]) == {"tarot_duel", "metadogg_sugoroku"} and "open to everyone" in J["decision"]
    assert not re.search(r"女の子|男の子|girl|boy", json.dumps(J, ensure_ascii=False)), "no game is locked to a gender"
    assert J["images"]["from_folders"].startswith("none used yet") and len(J["games"]["tarot_duel"]["cards"]) == 22
    assert "遊戯王" not in HTML and "Yu-Gi-Oh" not in HTML                                   # no third-party game name


def test_rules_and_shuffle():
    assert fg.beats(0, 21) and not fg.beats(21, 0) and fg.beats(5, 4) and not fg.beats(3, 9)
    p, c = fg.duel_deal(SEED)
    assert len(set(p + c)) == 10 and all(0 <= n < 22 for n in p + c) and (p, c) == fg.duel_deal(SEED) and fg.duel_deal(SEED + 1) != (p, c)
    for s in range(SEED, SEED + 200):
        ps, cs, rounds = fg.duel(s)
        assert max(ps, cs) == 3 and ps + cs == rounds <= 5
    wins = sum(fg.duel(s)[0] > fg.duel(s)[1] for s in range(1000, 1400))
    assert 120 < wins < 280                                                                     # fair: neither side always wins
    track, rolls = fg.sugoroku_setup(SEED)
    assert sorted(track) == sorted(list(range(1, 9)) * 2) and len(track) == 16 and len(rolls) == 300 and {1, 6} <= set(rolls) and set(rolls) <= set(range(1, 7))
    assert fg.sugoroku_replay(SEED, 0) == (0, 1) and all(fg.sugoroku_replay(SEED, k)[1] <= 9 for k in range(0, 300, 7))
    assert fg.sugoroku_replay(SEED, 300)[1] == 9                                                 # always finishable well within the rolls given


def test_the_page_is_complete_and_has_the_rest_sign():
    assert HTML.count('<symbol id="door-hanger"') == 1 and HTML.count('<symbol id="back-mono"') == 1 and "function doorHanger()" in HTML
    assert "休む" in HTML and "ひとつ もどす" in HTML and "おくらないし、ほぞんしません" in HTML and "娯楽" in HTML and "お金では ありません" in HTML


def test_in_a_real_browser_the_page_matches_the_python_rules():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_first_games.js"), str(NS / "play/first_games.html")], env=env, capture_output=True, text=True, timeout=200)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    ps, cs, rounds = fg.duel(SEED)
    assert o["handStart"] == 5 and o["cpuBacks"] == 5 and len(o["duelSteps"]) == rounds and o["duelFinal"] == "あなた %d — あいて %d" % (ps, cs)   # the page plays the same duel
    assert ("あなたの かち" in o["duelMsg"]) == (ps > cs)
    pos, nxt = fg.sugoroku_replay(SEED, 20)
    assert o["squares"] == 16 and o["here"] == 1 and o["sg20"] == "手数 20 / つぎに ひろう 数字: %s" % ("ぜんぶ あつめた" if nxt > 8 else nxt)
    assert o["sg18"] == "手数 18 / つぎに ひろう 数字: %s" % fg.sugoroku_replay(SEED, 18)[1]                                                    # undo works
    assert o["audioSrc"].startswith("blob:") and o["audioPaused"] is True and "my-song.wav" in o["audioLabel"]
    assert o["door"] == 1 and o["doorAfter"] == 0 and o["styleAttrs"] == 0
    assert o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_first_games():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("first_games", "タロット・デュエル", "METADOGG ソリティア双六", "だれでも", "名前と大きさだけ", "約 3 倍"))
