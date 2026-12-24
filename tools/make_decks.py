#!/usr/bin/env python3
"""Builds the three play-style decks (.pptx) from the project's own data. Original text only; no logos, no affiliation claims.

  python tools/make_decks.py [out_dir]     default: docs/decks
Numbers and lines come from personas.json, the banquet play, freedom.py, mentesearch_main.py and the solitaire rules, so the
decks cannot drift from the code. Every slide carries a source line and the words 草稿 / 署名なし.
"""
import json
import pathlib
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datasets.teaching_corpus import freedom, manga_mass, mentesearch_main as msm  # noqa: E402
from datasets import venetian_solitaire  # noqa: E402

NAVY, GOLD, INK, PALE = RGBColor(0x14, 0x1B, 0x34), RGBColor(0xC9, 0xA2, 0x4D), RGBColor(0x22, 0x26, 0x33), RGBColor(0xF4, 0xF1, 0xEA)
FONT = "Yu Gothic"
FOOT = "草稿・署名なし ／ 出典: "


def _font(run, size, bold=False, color=INK):
    run.font.size, run.font.bold, run.font.name = Pt(size), bold, FONT
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rpr.makeelement(qn(tag), {"typeface": FONT})
        rpr.append(el)


class Deck:
    def __init__(self, title):
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = Inches(13.333), Inches(7.5)
        self.title = title

    def _slide(self, title, source, notes=""):
        s = self.p.slides.add_slide(self.p.slide_layouts[6])
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = PALE
        bar = s.shapes.add_shape(1, 0, 0, self.p.slide_width, Inches(1.1))
        bar.fill.solid()
        bar.fill.fore_color.rgb = NAVY
        bar.line.fill.background()
        tb = s.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(12), Inches(0.8))
        r = tb.text_frame.paragraphs[0].add_run()
        r.text = title
        _font(r, 28, True, RGBColor(255, 255, 255))
        ft = s.shapes.add_textbox(Inches(0.6), Inches(6.95), Inches(12.1), Inches(0.4))
        r = ft.text_frame.paragraphs[0].add_run()
        r.text = FOOT + source
        _font(r, 11, False, RGBColor(0x66, 0x6B, 0x7A))
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def title_slide(self, title, sub, source):
        s = self._slide(title, source)
        tb = s.shapes.add_textbox(Inches(0.9), Inches(2.4), Inches(11.5), Inches(3))
        tf = tb.text_frame
        tf.word_wrap = True
        for i, line in enumerate(sub):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            r = p.add_run()
            r.text = line
            _font(r, 22 if i == 0 else 18, i == 0)
            p.space_after = Pt(10)

    def bullets(self, title, items, source, notes="", size=22):
        s = self._slide(title, source, notes)
        tb = s.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.7), Inches(5.2))
        tf = tb.text_frame
        tf.word_wrap = True
        for i, it in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            r = p.add_run()
            r.text = "・" + it
            _font(r, size)
            p.space_after = Pt(12)

    def table(self, title, header, rows, source, notes="", size=15, widths=None):
        s = self._slide(title, source, notes)
        h = Inches(0.42) * (len(rows) + 1)
        gt = s.shapes.add_table(len(rows) + 1, len(header), Inches(0.8), Inches(1.4), Inches(11.7), h).table
        if widths:
            for c, w in enumerate(widths):
                gt.columns[c].width = Inches(w)
        for c, t in enumerate(header):
            cell = gt.cell(0, c)
            cell.text = t
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY
            _font(cell.text_frame.paragraphs[0].runs[0], size, True, RGBColor(255, 255, 255))
        for r_i, row in enumerate(rows, 1):
            for c, t in enumerate(row):
                cell = gt.cell(r_i, c)
                cell.text = str(t)
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(255, 255, 255) if r_i % 2 else RGBColor(0xEC, 0xE8, 0xDD)
                _font(cell.text_frame.paragraphs[0].runs[0], size)

    def bar_chart(self, title, cats, series, source, caption, notes=""):
        s = self._slide(title, source, notes)
        cd = CategoryChartData()
        cd.categories = cats
        cd.add_series(series[0], series[1])
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.8), Inches(1.4), Inches(7.4), Inches(5.3), cd)
        ch = gf.chart
        ch.has_legend = False
        ch.font.size, ch.font.name = Pt(13), FONT
        ch.plots[0].has_data_labels = True
        ch.plots[0].data_labels.font.size = Pt(13)
        tb = s.shapes.add_textbox(Inches(8.5), Inches(1.5), Inches(4.3), Inches(5))
        tb.text_frame.word_wrap = True
        for i, line in enumerate(caption):
            p = tb.text_frame.paragraphs[0] if i == 0 else tb.text_frame.add_paragraph()
            r = p.add_run()
            r.text = line
            _font(r, 16)
            p.space_after = Pt(10)

    def save(self, path):
        self.p.save(path)
        return len(self.p.slides)


def data():
    pj = json.load(open(ROOT / "datasets/teaching_corpus/banquet/personas.json"))
    return pj, msm.MenteSearchMain()


def deck1(out):
    pj, _ = data()
    herb = [p for p in pj["personas"] if p["group"] == "herb"]
    flower = [p for p in pj["personas"] if p["group"] == "flower"]
    src = "datasets/teaching_corpus/banquet/long_table.md"
    d = Deck("長い食卓")
    d.title_slide("長い食卓", ["The Long Table", "十八席のボタニカルペルソナと、四つの影の広間", "創作草稿 2026-12-24 ／ すべてオリジナルのフィクション"], src)
    d.bullets("この資料について", ["オリジナルの創作。聖典の引用は含まない。", "預言者・使徒・神々は話者にも登場人物にもしない。", "席の人物はボタニカルCRNの一ユニットの声で、人間でも預言者でもない。", "数値・段階は仮置き（仮）。性能の主張はしない。"], src)
    d.bullets("広間の全景", ["夜明け前。北の壁に四つのアーチ、床に長い影が四本。", "中央に長い食卓。南に十席、北に八席、合計十八席。", "両端の椅子: 左はルナ(月の紋・sigAI)、右はレニア・フェアリー(螺旋の紋・quoAI)。", "卓の中央は空いている。旅人が入ると問いが現れる。", "卓の下に動物たち。目の高さの灯りが一つ。"], src)
    d.bullets("四つの影", ["顔なし・名前なし・声なし。動くのは光だけ。", "影は卓の手前で止まり、卓の上へは上がらない。", "誰の影と読むかは見る人の自由。", "語り手(書記)は預言者ではない。影は語りを照らす灯りの向こうにある。"], src, "預言者を描かない・話者にしない規則に沿う。")
    d.table("十席の香草・香辛料（南）", ["席", "ユニット", "名前"], [(p["seat"], p["unit"], p["name"]) for p in herb], src, size=14)
    d.table("八席の花（北）", ["席", "ユニット", "名前"], [(p["seat"], p["unit"], p["name"]) for p in flower], src, size=15)
    d.bullets("卓の中央の問い", ["「動物に最も学びを与えるのは、どんな香りか」", "尺度のない順位は好みにすぎない。", "まず尺度を決める。", "答えは短く、順に。"], src, size=26)
    d.bullets("戯曲 第一〜二場", ["第一場 入場: ルナ「問いは、聞き方が半分です。」", "レニア「尺度のない順位は、ただの好みです。」", "第二場 香草: セージ「傷は教師として高くつく。」", "タイム「一日を数えられる動物は、自分の失敗も数えられる。」", "パセ「見落としは、一番多い失敗です。」"], src)
    d.bullets("戯曲 第三〜四場", ["第三場 花: ミモザ「触れたら閉じる。それは臆病ではなく、測定です。」", "ロザン「棘は、距離を教える教師です。」", "第四場 順位: 基準は一つ。足さない場合を基準線とする。", "サフラ「基準線がなければ、私は何も言いません。」"], src)
    d.bullets("順位の決め方", ["固定した分割と乱数のもとで、ある香りを足したときの成績の伸び。", "足さない場合（基準線）との差で並べる。", "同点は同点。誤差の内側は順位をつけない。", "基準線のない「効果」は主張しない。"], src)
    d.bullets("失敗集合（観察者と記号）", ["失敗は預言者の声でなく、観察者の記録と式で書く。", "観察者A: recall(O,S) < threshold → 失敗と記録", "観察者B: claim(x) ∧ ¬evidence(x) → 除外", "観察者C: |S_t − S_(t−1)| > ε → 不安定と記録"], src)
    d.bullets("閉幕と問い返し", ["語り手「あなたは、どの動物に、最初にどの香りを足してみますか。」", "卓の中央の問いは、次の旅人のためにそのまま残される。", "朝。灯りが消え、動物の目の高さの灯りだけが残る。"], src, size=24)
    return d.save(out / "01_long_table.pptx")


def deck2(out):
    _, m = data()
    src = "datasets/teaching_corpus/mentesearch_main.py"
    d = Deck("二つのシルエット")
    d.title_slide("二つのシルエット", ["Two Silhouettes", "シルエットAとBが、同じ二語に独立して答える", "mentesearch-main/1 ・ 識別子 " + msm.NAMESPACE], src)
    d.bullets("二つの検索装置", ["ChartUI 検索 (髪)(花): 二語 → グラフとパラメーター。", "MENTE 検索 [placeholder (シルエットA)(シルエットB)]: 両シルエットに問う。", "placeholder = 外部のオーケストレーション層の差し込み口（未接続）。"], src)
    d.bullets("ChartUI 検索 (髪)(花)", ["ノード: 十八のボタニカルユニット（花8・香草香辛料10）。", "髪の語はウィッグコンテストで後から増える。", "辺: ユニットパックに記録された結びつきのみ。", "辺の重み: コーパス内の共起数。なければ空のまま表示する。"], "docs/plans/2026-12-24_mente_search_layers_and_decks.md")
    d.bullets("MENTE 検索 [placeholder (A)(B)]", ["シルエットA: ルナ系。シルエットB: レニア・フェアリー系。", "各シルエットは自分のコーパスの原文一行を、出典IDつきで返す。", "生成はしない。該当がなければ no_source で答えなし。", "既存の mentesearch.js の main(API) 経路が placeholder の位置。"], "desktop/sonnet/mentesearch.js")
    d.bullets("契約 mentesearch-main/1", ["呼び出し形: [ペルソナ名].(query, context_refs)", "A と B は互いの出力・コーパスを参照しない。", "他方の行を指す context_ref はエラー(CrossReference)。", "ネットワークなし。鍵は読まない。", "差し替え可能（試験用の固定応答でも動く）。"], src)
    d.table("シルエットA（香草10席 + ルナ）", ["ペルソナ"], [(n,) for n in m.A.persona_names], src, size=14)
    d.table("シルエットB（花8席 + レニア・フェアリー）", ["ペルソナ"], [(n,) for n in m.B.persona_names], src, size=14)
    q = "触れる 距離"
    res = m.ask_both(q)
    rows = [("A", res["A"]["persona"], res["A"]["answer"], ",".join(res["A"]["sources"])),
            ("B", res["B"]["persona"], res["B"]["answer"], ",".join(res["B"]["sources"]))]
    d.table("同じ二語に並べて答える: 「%s」" % q, ["側", "席", "答え（原文一行）", "出典ID"], [(a, b or "—", c or "（該当なし）", e or "—") for a, b, c, e in rows], src, "実際にコードを実行した結果。", size=16, widths=[1.0, 1.8, 6.4, 2.5])
    eng = manga_mass.MangaMassSearch(manga_mass.panels_from_play(), area_source="台詞長による代用値")
    sc = eng.scenes()
    d.bar_chart("場面キー (タイトル) : (ペルソナ数) とバブル質量", [x["key"] for x in sc], ("総バブル質量(仮)", [x["total_mass"] for x in sc]),
                "datasets/teaching_corpus/manga_mass.py ・ ledger/mass_evidence.json",
                ["質量 M = 面積比 × Σ w（文字2グラムの tf-idf、正規化なし）。コーパス最大を1とする。",
                 "ペルソナ数 = 既知の話者のうち M ≥ θ(0.15・仮) の行を持つ人数。",
                 "面積比は台詞長による代用値。作品の質を測るものではない。",
                 "第五場は語り手のみで、ペルソナのキーはない。"] + ["%s  A:B=%s" % (x["key"], x["mass_A_to_B"]) for x in sc],
                "実データの実行結果。数字はすべて仮。")
    led = eng.ledger_rows()
    big = {}
    for r in led:
        if r["scene_title"] not in big or r["mass"] > big[r["scene_title"]]["mass"]:
            big[r["scene_title"]] = r
    rows = [(t, r["speaker"], r["mass"], " / ".join("%s(%.3f)" % (x["term"], x["mass_contribution"]) for x in r["top_terms"]), "%.0f%%" % (100 * r["explained_share"])) for t, r in big.items()]
    d.table("質量に効いた文字2グラム 上位5（場面ごとの最大質量の行）", ["場面", "話者", "質量", "上位5（寄与）", "上位5の説明率"], rows,
            "datasets/teaching_corpus/ledger/mass_evidence.json", "各語の寄与は足し合わせると行の質量になる。上位5つで説明できるのは一部だけ。仮。", size=13, widths=[2.6, 1.9, 0.9, 5.2, 1.1])
    tiers = [(lv, "{:,}".format(ch), pe, go, pa) for lv, ch, pe, go, pa in freedom.PLACEHOLDER_TIERS]
    d.table("自由度（仮置き）", ["段階", "文字数", "ペルソナ数", "福音書数", "二署名の論文数"], tiers, "datasets/teaching_corpus/freedom.py", "段階の数字はすべて仮。結果には必ず「仮」と付ける。", size=16)
    d.bullets("placeholder とは", ["Gemini 側で確定した識別子: " + msm.NAMESPACE, "層の本体は未接続。契約だけがある。", "識別子はラベルであり、提携・推薦を意味しない。"], src)
    return d.save(out / "02_two_silhouettes.pptx")


def deck3(out):
    r = venetian_solitaire.RULES
    src = "datasets/teaching_corpus/whitepaper.py ・ tools/whitepaper_cli.py"
    d = Deck("二つの署名")
    d.title_slide("二つの署名", ["The Two Signatures", "ホワイトペーパー（ドラフト 0.1）の二重署名と鍵引き継ぎ", "署名欄は空欄のまま"], src)
    d.bullets("二人署名の規則", ["本文のSHA-256（用途の前置き付き）に、別々の2つの鍵が署名する。", "同じ鍵の二重署名は一人と数える。", "署名は「この鍵の持ち主がこの文面を保証する」ことだけを示す。誰が持ち主かは示さない。", "Ed25519（古典暗号）。「量子耐性」とは言わない。"], src)
    d.bullets("署名の流れ（手元のマシンで）", ["python tools/whitepaper_cli.py keygen --out a.sigkey", "… bundle --md paper.md --out paper.bundle.json", "… sign --bundle paper.bundle.json --key a.sigkey （もう一人も別の鍵で）", "… verify --bundle paper.bundle.json → 二人で合格(終了コード0)", "秘密鍵は 0600 のファイルにだけ置く。表示・コミットしない。"], src, size=20)
    d.bullets("一文字でも変えると無効", ["本文を編集すると、すべての署名が無効になる。", "再署名が必要。", "署名の後で変わった文面は、検証で必ず見つかる。"], src, size=26)
    d.bullets("鍵引き継ぎ声明", ["役割（白書の枠、Candy-flash 共同署名）の鍵を次の保持者へ渡す声明。", "元の保持者と次の保持者の両方が、同じ声明に署名して初めて有効。", "動くのは公開鍵だけ。秘密鍵は渡さない。", "自分自身への引き継ぎ・別の声明への流用は無効。"], src)
    d.bullets("論文の数え方（自由度）", ["論文は二つ以上の別々の鍵の有効な署名があるものだけ数える。", "文字数・ペルソナ数・福音書数・論文数の四つで段階が決まる。", "段階の数字は仮置き。結果には必ず「仮」。"], "datasets/teaching_corpus/freedom.py")
    d.bullets("ヴェネチアン・ソリティア枠（基本規則のみ）", ["デッキ%d組・%d枚、場札%d列、組札%d枠" % (r["decks"], r["cards"], r["tableau_columns"], r["foundations"]), "デヴィルズシックス %d枚" % r["devils_six"]["cards"], "空列にはKのみ置ける。K列はディールの対象外。", "これ以外の規則は未確定で、推測しない。"], "datasets/venetian_solitaire/rules.json")
    d.bullets("限界と署名欄", ["性能の数字なし。どの提供元とも提携なし。神学上の主張なし。", "署名欄 1: ____ （鍵ID）", "署名欄 2: ____ （別の鍵ID）", "現在の署名数: 0 → 状態は draft"], "docs/papers/genesis_mesh_whitepaper_draft.bundle.json", size=24)
    return d.save(out / "03_two_signatures.pptx")


def main(argv):
    out = pathlib.Path(argv[1] if len(argv) > 1 else ROOT / "docs/decks")
    out.mkdir(parents=True, exist_ok=True)
    print({"deck1": deck1(out), "deck2": deck2(out), "deck3": deck3(out)})


if __name__ == "__main__":
    main(sys.argv)
