#!/usr/bin/env python3
"""Profiles that pair each gemFairy of the play with one product of a hair-care maker (SUNCALL's Mintvell line, from the owner's brochures), with catch-phrases written for the game.
Everything is a DRAFT for the play and for a sales conversation: the makers have not agreed, nothing is endorsed, product names are only the makers' names for their products,
no health, ingredient, price or 'best' claims are made. The second maker's slot is empty: its products could not be confirmed by a web search and were not guessed.
The three pasted pictures are NOT stored (this repository is public and the pictures are the makers' promotional material): only a record of what the owner supplied is kept."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

IMAGES = [
    {"id": "set_2025_box", "sha256": "49d0710b67eec60d033448abb0060259f2ae3c95ee7a8e116dad8069f7a90ee6", "size": [447, 447], "shows": "a boxed limited body-soap set (2025): marine-blue shampoo, a body soap with a polar-bear-and-banana design, a small conditioner, sparkle-pink shampoo"},
    {"id": "set_2026_contents", "sha256": "21897129eea7378f6207d22fbaa50d015da81438e1276f13d8de5da505ff7ef1", "size": [500, 500], "shows": "a set list for 2026: marine-blue shampoo 250 mL, Sunny's shampoo 250 mL, cool-spa conditioner 50 mL, and a non-sale body soap 160 mL as a service item"},
    {"id": "body_soap_six_designs", "sha256": "26768f3dfdcea18237d96124af08638b6a14aec0a5361d02992e32e93224fb40", "size": [1104, 980], "shows": "six bottle designs of a 160 mL body soap (seals and a penguin, surfboards, a beach, a deep sea with sharks and cats, polar bears on a beach, paint splashes with a polar bear painter); the maker's line: a clean floral-soap scent"},
]
PRODUCTS = {
    "fresh_green": "ミントベル フレッシュグリーンシャンプー 50mL", "sparkle_pink": "ミントベル スパークルピンクシャンプー 50mL", "marine_blue": "ミントベル マリンブルーシャンプー 50mL",
    "sunnys": "ミントベル サニーズシャンプー 50mL", "cool_spa_conditioner": "ミントベル クールスパコンディショナー 50mL", "botanience_shampoo": "ボタニエンス シャンプー 50ml",
}
PROFILES = [
    {"fairy": "ヤロウ", "gem": "gemGreen", "role": "旅の案内役", "product": "fresh_green", "why": "緑の瓶と、旅のはじまりの案内役", "lines": ["みどりの 風で、旅の はじまり。", "朝の しらべを、さわやかに。", "ヤロウの おきにいり、フレッシュグリーン。"]},
    {"fairy": "ソレル", "gem": "gemRed", "role": "外科の妖精(医者の考え方)", "product": "sparkle_pink", "why": "赤みのある ピンクの瓶。ソレルは 健康の 話は しない(ゲームの 中の 好みだけ)", "lines": ["きらきらの ピンクで、気分を ととのえる。", "いそがしい 日の あとにも、ひと息。", "ソレルの おふろ時間の おとも。"]},
    {"fairy": "カラ", "gem": "gemBlue", "role": "絵の妖精(批評家の目)", "product": "marine_blue", "why": "青い瓶は、絵の具の青のよう", "lines": ["あおを ひとすじ、てのひらの うみ。", "えのぐの ような、あおい ボトル。", "あした えがく 色は、マリンブルー。"]},
    {"fairy": "モル", "gem": None, "role": "土を掘る妖精", "product": "botanience_shampoo", "why": "土を掘る妖精に、植物の名の ブランド。メーカーの 香りの 説明は「ボタニカルハーブの 香り」", "lines": ["つちを ほったら、ハーブの 庭が ひろがった。", "ボタニカルな 香りの する おふろ。", "モルが みつけた、はっぱの たからもの。"]},
    {"fairy": "紫(ゆかり)", "gem": "gemPurple", "role": "国ごとの違いを見る係", "product": "cool_spa_conditioner", "why": "小さな瓶は旅のかばんに。ホテルの洗面台に置かれるような大きさ", "lines": ["ちいさな ボトルを、旅の かばんに。", "ホテルの 洗面台の、ちいさな おくりもの。", "くにが かわっても、おなじ ひと息。"]},
]
SHOP_SEEN = {"Mintvell": ["マリンブルーセット2026", "マリンブルーシャンプー 50mL", "フレッシュグリーンシャンプー 50mL", "サニーズシャンプー 50mL", "スパークルピンクシャンプー 50mL", "クールスパコンディショナー 50mL"],
             "Botanience": ["ハイドレート RX セット", "シャンプー 50ml", "トリートメント 50g", "スキャルプサプリ シャンプー 50mL", "スキャルプサプリ トリートメント 40g", "シャンプー ハイドレート RX 50ml", "トリートメント ハイドレート RX 40g", "ストレートヘアオイル モイスト 10mL", "ストレートヘアオイル グロス 10mL", "ユースフルオイル 10mL"],
             "R-21": ["ストレート ヘアオイル モイスト 10mL", "ストレート ヘアオイル グロス 10mL", "シャンプー 50mL", "トリートメント 40g", "シャンプー EX 50mL", "トリートメント EX 40g"],
             "R21 Botanielle (a separate line)": ["キャンペーンセット(ポンプ)", "シャンプー 100mL と 500mL(詰替あり)", "トリートメント 100g と 500g(詰替あり)", "ヘアケア 500サイズ詰替セット"]}
OPEN_SLOTS = [{"product": "sunnys", "note": "Sunny's (orange) has no fairy yet: a new fairy or the owner's choice"}]
SECOND_MAKER = {"name": "リズム社 (rizumu.co.jp)", "status": "empty", "why": "two web searches found no product line under this name, so nothing was guessed; please paste its brochure or product names", "profiles": []}
RULES = ["catch-phrases say how it looks, feels in the story or where it is used; never what it does to hair, skin or health", "no ingredients, no prices, no comparisons, no 'best' or 'No.1'",
         "product names are the makers' own names for their products; nothing here is endorsed by, or affiliated with, the maker", "permission of the maker comes before any public use of these phrases",
         "the pictures are not stored; keep the original files on your own machine"]


def build():
    return {"schema": "fairy-shampoo-profiles/1", "date": "2027-01-03", "maker": "SUNCALL (lines: Mintvell and Botanience), from the owner's brochures and the maker's own online shop, read on 2027-01-03; prices are deliberately not recorded", "status": "draft for the play and for a sales conversation; the maker has not agreed",
            "products": PRODUCTS, "profiles": PROFILES, "open_slots": OPEN_SLOTS, "second_maker": SECOND_MAKER, "rules": RULES,
            "source_note": "the product names are the ones on the maker's own online shop (50 mL / 40 g trial sizes); the brochures (three pictures, recorded below) also show 250 mL bottles and a body soap that are not on the shop page; a retail listing says an older Marine Blue was renewed, so the current specification must be confirmed with the maker",
            "shop_seen": SHOP_SEEN,
            "reference_images": {"stored": False, "why": "both repositories are public and the pictures are the makers' promotional material", "records": IMAGES, "supplied_by": "the owner, from a salon that receives the makers' brochures and free sample sets"}}


def main():
    d = build()
    (ROOT / "play/fairy_shampoo_profiles.json").write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    md = ["# gemFairy と シャンプーの プロフィール(下書き)", "", "**メーカー**: SUNCALL の Mintvell(オーナーの資料から)。**下書き**で、メーカーの同意はまだない。", ""]
    for p in PROFILES:
        md += ["## %s(%s)× %s" % (p["fairy"], p["role"], PRODUCTS[p["product"]]), "理由: " + p["why"], ""] + ["- 「%s」" % l for l in p["lines"]] + [""]
    md += ["## まだ決まっていない", "- サニーズ(オレンジ)は、妖精が いない。", "- **リズム社**: 検索で 製品を 確認できなかったので、何も あてはめていない。資料か 製品名を 貼って ください。", "", "## 決まりごと"] + ["- " + r for r in RULES] + [""]
    (ROOT / "docs/fairy_shampoo_profiles.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote play/fairy_shampoo_profiles.json and docs/fairy_shampoo_profiles.md")


if __name__ == "__main__":
    sys.exit(main())
