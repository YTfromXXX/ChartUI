#!/usr/bin/env python3
"""Skin- and hair-care EDUCATION units for the gemFairies' BCRN_File (the in-game card; points, not money). One unit per fairy, each with three plain points and one closed question.
It teaches how to READ a label and how to use a product carefully; it recommends no product, gives no medical advice and repeats no maker's effect claim as fact.
The R-21 example is a practice sentence taken from a retail listing (cosme.net, not the maker's own page) and is marked unverified; the name 'Botanience' could only be seen in the title of one retail page, so it is not treated as a confirmed series name."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

UNITS = [
    {"fairy": "ヤロウ", "title": "ラベルの 読み方(ぜんぶの 成分)", "points": ["全成分表示は、多い ものから じゅんに 書く きまりが ある(1% 以下は じゅんばん 自由)。", "「〜と うたっている」ことと、「じっさいに そうなる」ことは べつ。", "言葉の 意味は 会社ごとに ちがうことが ある。(「無添加」は 決まった 基準が 一つでは ない)"],
     "question": {"q": "成分表の はじめの ほうに 書かれて いるのは?", "choices": ["少ない 成分", "多い 成分", "ランダム"], "answer": 1}},
    {"fairy": "ソレル", "title": "つかう まえの パッチテスト", "points": ["はじめての ものは、うでの 内がわに 少しだけ ぬって、ようすを 見る。", "赤み・かゆみ・ひりひりが 出たら、すぐ つかうのを やめる。", "つづく ときは、皮膚科の 先生に そうだんする。(ゲームの 中の 妖精は 診断を しません)"],
     "question": {"q": "ひりひりが 出たとき、まず することは?", "choices": ["もっと ぬる", "つかうのを やめる", "がまん する"], "answer": 1}},
    {"fairy": "カラ", "title": "色と 香りの 言葉", "points": ["「無着色」「無香料」は、書いて ある 意味を 読んで たしかめる。", "色や 香りが すきか どうかは、人に よって ちがう。すきな ものを えらんで いい。", "きれいな 瓶の 色と、中身の はたらきは、べつの 話。"],
     "question": {"q": "瓶の 色が きれいだと、中身の はたらきも いい?", "choices": ["いい", "かんけい ない(べつの 話)", "かならず わるい"], "answer": 1}},
    {"fairy": "モル", "title": "すすぎ(のこさない 工夫)", "points": ["泡や ぬめりが なくなるまで、ていねいに 流す。", "目に 入ったら、すぐ 水で 洗い流す。", "ボトルの 使いかたの 書きかたを、さいごまで 読む。"],
     "question": {"q": "すすぎの めやすは?", "choices": ["においが 消える まで", "ぬめりが なくなる まで", "30 秒 だけ"], "answer": 1}},
    {"fairy": "紫(ゆかり)", "title": "旅さきでの 表示の 見かた", "points": ["国ごとに 表示の きまりが ちがう。旅さきでは、ふだんの 習慣で 決めつけない。", "小さい 瓶は ホテルや 旅行で つかいやすい。つかう 前に 表示を 読む。", "わからない 言葉は、お店の 人に 聞いて いい。"],
     "question": {"q": "旅さきの 表示は?", "choices": ["ふだんと 同じと 決める", "読んで たしかめる", "読まない"], "answer": 1}},
]
PRACTICE = {"label": "ラベルの 読み方の れんしゅう(商品の すすめでは ありません)",
            "sentence_from_a_retail_listing": "「21 種類の 植物美容エキスを 配合し、合成香料・合成着色料は 無配合」(R-21 の 小売りの ページの 文。メーカーの ページでは なく、未確認)",
            "exercise": ["どこまでが 「書いて ある こと」?", "「整える」など、はたらきを 言う 言葉は どれ?(メーカーの 説明で、たしかめた わけでは ない)", "自分の かみや 肌に 合うかは、この 文では わからない。"],
            "botanience_note": "「ボタニエンス」は、小売りの 1 つの ページの 題にしか 見えず、シリーズ名としては 確認できなかった。"}
PENDING_HOST = {"url_given_by_owner": "the maker's online shop", "status": "not read: this session's network does not allow the host; the owner is asked to allow it", "what_waits": ["the owner's free choice of products for the profiles", "maker-stated details of R-21 and the Botanience line"]}
RULES = ["education only: no diagnosis, no treatment, no product recommendation", "a maker's or retailer's effect words are quoted as 'it says', never as fact", "no price, no comparison, no 'best'",
         "if skin or scalp trouble continues, see a doctor (stated in the game too)", "the unit gives in-game points like any lesson; points are not money; rest is always offered"]


def build():
    return {"schema": "skincare-education/1", "date": "2027-01-03", "extends": "BCRN_File of each gemFairy (in-game card)", "units": UNITS, "practice": PRACTICE, "pending": PENDING_HOST, "rules": RULES}


def main():
    d = build()
    (ROOT / "play/skincare_education.json").write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    md = ["# スキンケアの きょういく(gemFairy の BCRN_File の 拡張)", "", "ラベルの 読みかたと、あんぜんな つかいかたを まなぶ。商品の すすめ、診断、治療の 話は しない。", ""]
    for u in UNITS:
        md += ["## %s: %s" % (u["fairy"], u["title"])] + ["- " + p for p in u["points"]] + ["", "もんだい: " + u["question"]["q"] + "(" + " / ".join(u["question"]["choices"]) + ")", ""]
    md += ["## " + PRACTICE["label"], PRACTICE["sentence_from_a_retail_listing"], ""] + ["- " + e for e in PRACTICE["exercise"]] + ["", PRACTICE["botanience_note"], "", "## まだ", "- メーカーの ショップの ページは、この 環境では 読めない(許可が いる)。", ""]
    (ROOT / "docs/skincare_education.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote play/skincare_education.json and docs/skincare_education.md")


if __name__ == "__main__":
    sys.exit(main())
