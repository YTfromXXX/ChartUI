#!/usr/bin/env python3
"""Skin- and hair-care EDUCATION units for the gemFairies' BCRN_File (the in-game card; points, not money). One unit per fairy, each with three plain points and one closed question.
It teaches how to READ a label and how to use a product carefully; it recommends no product, gives no medical advice and repeats no maker's effect claim as fact.
The practice sentences are the maker's own words from its online shop (read on 2027-01-03), quoted short and marked as 'it says'; the earlier idea that 'Botanience' was unconfirmed was wrong: it is a brand on the maker's own shop."""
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
            "source": "the maker's own online shop, a Botanience 50 ml shampoo page, read on 2027-01-03; short quotes only",
            "sentences": ["「21 種類の 植物美容エキス※1 が 毛髪を 保護し、…」と 書いて ある", "「※1」の あとに、エキスの 名前が ならんで いる(ちゅうしゃくの 読み方)", "「ご使用方法」: 髪を ぬらしてから 適量を とり、洗い、よく すすぐ(これは 使い方の 事実)"],
            "exercise": ["「保護し」「導きます」のような、はたらきを 言う 言葉に しるしを つけよう(メーカーが そう 言って いる、という 意味)。", "「※」は、言葉の 説明が 下に ある しるし。下まで 読もう。", "知らない 成分の 名前は、そのまま 信じたり、こわがったり せず、メーカーか 専門家に 聞く。", "自分の かみや 肌に 合うかは、この 文では わからない。パッチテストで たしかめる。"],
            "brands_on_the_shop": ["Mintvell", "Botanience", "R-21", "R21 Botanielle(べつの ライン)"],
            "botanience_note": "「ボタニエンス」は、メーカーの ショップに 公式の ブランドとして 載って いた(先の 「未確認」は、小売りの ページしか 見て いなかった ための まちがい)。"}
PENDING_HOST = {"url_given_by_owner": "the maker's online shop", "status": "read on 2027-01-03 after the owner allowed the host; product names only, prices not recorded", "what_waits": ["a longer unit on R-21 (only its product names were read so far)", "the owner's review of the catch-phrases"]}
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
    md += ["## " + PRACTICE["label"], "出どころ: メーカーの 公式ショップ(2027-01-03 に 読んだ)。みじかい ひよう だけ。", ""] + ["- " + s for s in PRACTICE["sentences"]] + [""] + ["- " + e for e in PRACTICE["exercise"]] + ["", PRACTICE["botanience_note"], "", "## まだ", "- R-21 は 商品名だけ 読んだ。もっと くわしい たんげんは、このあと。", ""]
    (ROOT / "docs/skincare_education.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote play/skincare_education.json and docs/skincare_education.md")


if __name__ == "__main__":
    sys.exit(main())
