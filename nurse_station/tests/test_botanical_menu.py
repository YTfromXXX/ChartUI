import copy
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("botanical_menu", NS / "deck/botanical_menu.py")
bm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bm)
S = json.loads((NS / "play/botanical_menu.json").read_text(encoding="utf-8"))
HTML = (NS / "play/botanical_menu.html").read_text(encoding="utf-8")


def test_spec_and_page_are_valid_current_deterministic_and_have_no_script():
    assert bm.check(S, HTML) is True
    assert HTML == bm.build_html(S) == bm.build_html(S) and len(HTML) < 30000
    assert "<script" not in HTML and "script-src" not in HTML and "default-src 'none'" in HTML and "form-action 'none'" in HTML
    assert HTML.count("<figure") == 6 and HTML.count("href=") == 4 and 'href="botanical_shop.html"' in HTML and all('href="red_shop_lab.html#r%d"' % i in HTML for i in (1, 2, 3)) and (NS / "play/botanical_shop.html").exists()


def test_red_fronts_the_ai_wig_first_and_purple_the_classical_datasets_and_all_six_cards_are_empty_listings():
    assert list(S["shops"]) == ["red", "purple"] and S["shops"]["red"]["front"] == "ai_wig" and S["shops"]["purple"]["front"] == "classical_dataset"
    assert HTML.index("紅の店") < HTML.index("紫の店") and HTML.index('class="red"') < HTML.index('class="purple"')
    assert [c["id"] for c in S["cards"]] == ["r1", "r2", "r3", "p1", "p2", "p3"]
    for c in S["cards"]:
        assert c["status"] == "unregistered" and c["content"] is None and c["title_slot"] == "empty" and c["provenance"] == {"required": True, "record": None, "kind_of_record": "USE"}
    assert HTML.count("登録前") >= 6 and "これはデモです" in HTML


def test_nothing_of_the_owner_or_the_family_is_copied_in_and_registration_goes_through_the_provenance_record():
    r = S["registration"]
    assert r["module"] == "provenance_record.py" and (NS / r["module"]).exists() and r["metadata_only"] is True
    assert r["owner_images_copied_in"] is False and r["owner_books_copied_in"] is False and r["family_details_stored"] is False
    assert "<image" not in HTML and "data:image" not in HTML and "base64" not in HTML and "<img" not in HTML
    for w in ("叔母", "親", "師範", "家族の", "生花"):
        assert w not in HTML, w
    assert not list((NS / "play").glob("*.webp")) and not [q for q in (NS / "play").glob("*.png") if q.name not in ("shop_window_art.png", "gemred_portrait.png")] and not list((NS / "play").glob("*.jpg"))


def test_no_third_party_mark_pressure_payment_reminder_or_input_and_what_was_not_built_is_listed():
    for w in bm.BRAND_WORDS + bm.URGENT:
        assert w not in HTML, w
    assert "<input" not in HTML and "<form" not in HTML and "<textarea" not in HTML and "https://" not in HTML
    assert len(S["not_built"]) == 3 and "お会計の催促を早めるポップアップ" in S["not_built"][0] and "第三者のブランド" in S["not_built"][1] and "取り込み" in S["not_built"][2]
    b = S["banners"][0]
    assert b["urgent"] is False and b["timer"] is False and b["scarcity"] is False and "任意" in b["label"] and "デモ" in b["label"] and "出金不可" in b["label"]
    assert "no payment reminder" in S["note"] and "no third-party mark" in S["note"] and "休んでもかまいません" in HTML


def _pw():
    import os
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_the_menu_shows_six_cards_with_no_errors_and_no_requests():
    import os
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:620,height:900}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s');const n=await p.locator('figure.card svg').count();const sec=await p.evaluate(()=>[...document.querySelectorAll('section')].map(s=>s.className));const w=await p.evaluate(()=>[...document.querySelectorAll('.red .card svg')].map(x=>x.getBoundingClientRect().width>[...document.querySelectorAll('.purple .card svg')][0].getBoundingClientRect().width));
console.log(JSON.stringify({e,f,n,sec,w}));await b.close();})()""" % str(NS / "play/botanical_menu.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["e"] == [] and o["f"] == [] and o["n"] == 6 and o["sec"] == ["red", "purple"] and o["w"] == [True, True, True]             # red's cards are larger: the wig is in front


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s.update(fictional=False), "front|note|fiction"), (lambda s: s["shops"]["red"].update(front="classical_dataset"), "fronts the AI wig"), (lambda s: s["cards"].pop(), "three cards"),
    (lambda s: s["cards"][0].update(status="registered"), "empty, unregistered"), (lambda s: s["cards"][0].update(content="画像"), "empty, unregistered"), (lambda s: s["cards"][1]["provenance"].update(required=False), "empty, unregistered"),
    (lambda s: s["cards"][3].update(kind="ai_wig"), "card kinds"), (lambda s: s["registration"].update(owner_images_copied_in=True), "metadata only"), (lambda s: s["registration"].update(family_details_stored=True), "metadata only"),
    (lambda s: s["banners"][0].update(urgent=True), "calm, optional"), (lambda s: s["banners"][0].update(label="お花の店へ"), "calm, optional"), (lambda s: s["banners"][0].update(to="https://example.com"), "calm, optional"),
    (lambda s: s["not_built"].pop(), "three things"), (lambda s: s["guards"].pop(), "seven guards"), (lambda s: s.update(note="menu"), "must state"),
    (lambda s: s["shops"]["red"].update(blurb="今すぐ見る"), "banned"), (lambda s: s["cards"][0].update(title="IBM の札"), "banned"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        bm.check(s, bm.build_html(S) if True else HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>1</script></body>"), "no script"), (lambda h: h.replace("</body>", '<input type="text"></body>'), "no input"), (lambda h: h.replace("</style>", "x</style>"), "pinned|no script"),
    (lambda h: h.replace("</body>", '<a href="https://example.com">x</a></body>'), "no input|external|exactly one"), (lambda h: h.replace('class="tag">登録前<', 'class="tag">済<', 1), "six empty"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        bm.check(S, mut(HTML))
