#!/usr/bin/env python3
"""A careful inspection record for the six pictures the owner showed on 3 January 2027 (JST), as posters or poster ideas: what each is (in words), what was found, what is done with it.
No picture is stored or copied. Words only. The decisions follow the standing rules: no sexualised image, no third-party logo or trademark statement, no affiliation claim, no real person as a speaker, and a third-party photo stays third-party even when its colours are changed.
  python deck/poster_inspection.py   # writes play/poster_inspection.json and docs/poster_inspection.md"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

IMAGES = [
    {"no": 1, "what": "a screenshot of the four card-back designs made from the owner's silhouette (black-and-white pair, a colour pair with side bars, two 3 x 4 tile patterns) shown on light cards with the colours inverted (for example the blue pair appears orange)",
     "owner_own_design": True, "third_party": False, "sexualised": False,
     "findings": ["the rotation symmetry still holds when the colours are inverted: the pair and the mirrored tiles are unchanged", "on a light card the silhouette reads well; the fine texture of the head-dress is clearer than on black", "orange is not in the 36-colour palette itself: it is the inversion of the blue (#007dd0 becomes #ff822f)"],
     "decision": "use", "decision_ja": "使う", "reuse": "a light variant of the card backs (paper-coloured card, ink silhouettes) is a good second family; DECIDED by the owner on 2027-01-03 and built (20 light designs; the palette colours that do not read on paper are left out)"},
    {"no": 2, "what": "the fashion photograph seen before (a person seen from behind with a satin hair bow) with the colours inverted to blue, the owner's record-disc emblem and handwritten wordmark laid over it, and an English caption by the photograph's rights holder about a famous person's trademark and permission, cut off at the edge",
     "owner_own_design": "the emblem and wordmark only", "third_party": True, "sexualised": False,
     "findings": ["the photograph belongs to someone else, and inverting its colours does not change that", "the caption is the original advertiser's statement of its own permission from a famous person's estate; on the owner's poster it would read as if the owner had that permission", "the owner's emblem (a record disc with radial ticks, a dusty-rose label) and the handwritten wordmark are the owner's own and can be redrawn in code"],
     "decision": "do not use the photograph or the caption", "decision_ja": "写真と英文は使わない(エンブレムと文字は、描き直して使う)", "reuse": "the emblem and the wordmark, redrawn (done in the poster draft)"},
    {"no": 3, "what": "two panels in mint green and pale colours: on the left a door-hanger sign on a door knob with a small fairy figure at its foot; on the right a framed picture of a fairy with wings and a flower crown, colours inverted and washed out",
     "owner_own_design": "unknown", "third_party": "unknown", "sexualised": "likely: the fairy's body is drawn with little or no clothing as far as can be seen through the inverted colours, and it cannot be checked",
     "findings": ["the fairy figure cannot be confirmed to be free of sexualised drawing because the colours are inverted and faint; under the standing rule it is not embedded", "the door hanger itself is a lovely idea: a sign that says 'please leave me alone' is a perfect picture for the REST button"],
     "decision": "do not use the fairy", "decision_ja": "妖精は使わない(ドアの札の着想だけ)", "reuse": "the door-hanger as an original drawing for the rest panel (no figure on it); DECIDED by the owner on 2027-01-03 and built (deck/door_hanger.py, in six pages)"},
    {"no": 4, "what": "a dense collage of many semi-transparent layers: a travel-booking screen with English text and fields ('Dates', 'Travelers', 'Ask anything'), a fighting-game style score bar, photographs of a fountain and a street, the mint door-hanger panel, a fairy figure, and a large fantasy illustration of a figure with an ornate top and a blue crown",
     "owner_own_design": "unknown", "third_party": True, "sexualised": True,
     "findings": ["parts are screenshots of someone else's app and game interface, and photographs of real places by others", "the large illustration and the fairy figure are drawn in a sexualised way", "as a technique, layered translucent planes are a good picture of a mixed-reality room"],
     "decision": "do not use", "decision_ja": "使わない(重ねる表現の着想だけ)", "reuse": "the idea of layered translucent planes as an original drawing of the MR space (done in the poster draft as a cube and stacked frames)"},
    {"no": 5, "what": "a commercial poster of a hair-care brand's 2025 renewal: a dark charcoal background, four glowing translucent coloured bottles (orange, green, violet, grey) each in a hand-drawn white line frame stacked like blocks, a doodled leaf sprig, handwritten product names along the lines, a brand logo and a product name",
     "owner_own_design": False, "third_party": True, "sexualised": False,
     "findings": ["it is a real company's advertisement: the logo, the brand name, the product names and the bottle designs are theirs and are not used", "no affiliation with that company is claimed or implied", "the composition idea (hand-drawn frames holding luminous objects, stacked like blocks, with handwritten labels and a plant sprig on a dark ground) is a general way of drawing and can be done with our own content"],
     "decision": "do not copy; take the composition idea only", "decision_ja": "そのままは使わない(構図の着想だけ)", "reuse": "an original poster: five hand-drawn frames holding the owner's silhouettes in palette colours, labelled with the five layers (done as the poster draft)"},
    {"no": 6, "what": "a top-down photograph, colours inverted, of the same brand's bottles and glassware scattered diagonally with long shadows on a dark table; legible product names on the bottles",
     "owner_own_design": False, "third_party": True, "sexualised": False,
     "findings": ["the same company's products and names: not used", "the palette (saturated aqua, orange, magenta and blue on a dark warm grey) and the long diagonal shadows are inspiration only; the 36-colour palette already covers that range"],
     "decision": "do not use", "decision_ja": "使わない", "reuse": "none beyond the general idea of glowing colours on a dark ground"},
]

JA = {
    1: {"what": "私たちのカード裏面 4 種(白黒の対、色つきの対と両側の帯、3×4 の模様 2 種)を、明るいカードの上で、色を反転させて見た画面。", "findings": ["色を反転しても、180 度回転の対称は崩れない(対と、向かい合うタイルは、そのまま)。", "明るいカードの上では、影絵の頭飾りの細かい模様が、黒地より読みやすい。", "橙は、36 色の配色そのものではなく、青(#007dd0)の反転(#ff822f)。"], "reuse": "明るい版(紙の色のカードに、墨色の影絵)は、2 つ目の系統として良い。**あなたが「作る」と決めて(2027-01-03)、作った**(20 種。紙の上で読めない薄い色は外した)。"},
    2: {"what": "前にも見た、後ろ姿の人物とサテンのリボンの写真を、青く反転し、あなたのレコード盤のエンブレムと手書きの文字を重ね、写真の権利者による英文(有名な人物の商標と許諾)が、端で切れたもの。", "findings": ["写真は他の人のもの。色を反転しても、権利は変わらない。", "英文は、元の広告主が、自分の許諾を述べたもの。あなたのポスターに付くと、あなたが許諾を得ているように読める。", "レコード盤のエンブレム(放射状の細い線、くすんだ薔薇色のラベル)と、手書きの文字は、あなたのもので、コードで描き直せる。"], "reuse": "エンブレムと文字を、描き直して使う(ポスターの草案で実施)。"},
    3: {"what": "ミント色の 2 枚:左は、ドアノブに掛ける札(足もとに小さな妖精)、右は、翅と花の冠の妖精の額入りの絵。色は反転して、薄い。", "findings": ["妖精は、色が反転して薄いため、性的な描き方でないことを確かめられない(見える範囲では、衣服が少ない)。決めた線により、使わない。", "ドアノブの札そのものは、すてきな着想。「そっとしておいて」の札は、**休むボタンの絵**にぴったり。"], "reuse": "ドアの札を、妖精なしで、自分で描いて、休むパネルに使う。**あなたが「使う」と決めて(2027-01-03)、6 ページに実装した**(`deck/door_hanger.py`)。"},
    4: {"what": "半透明の層を、たくさん重ねたコラージュ。旅行予約の画面(英語の文字と入力欄)、格闘ゲーム風の得点の帯、噴水と街並みの写真、ミント色の札、妖精、青い冠の大きなファンタジーの人物の絵。", "findings": ["他の人のアプリとゲームの画面の切り抜き、他の人が撮った実在の場所の写真が含まれる。", "大きな人物の絵と妖精は、性的に強調した描き方。", "技法としての「半透明の面の重なり」は、MR の部屋の絵として良い。"], "reuse": "半透明の面の重なりを、自分の絵で(ポスターの草案では、立方体と積んだ枠で表した)。"},
    5: {"what": "ヘアケアの会社の、2025 年のリニューアルの広告ポスター。暗い炭色の背景に、光る半透明の 4 本のボトル(橙、緑、紫、灰)が、手描きの白い線の枠に入って、ブロックのように積まれ、葉の小枝の落書き、手書きの商品名、会社のロゴと商品名。", "findings": ["実在の会社の広告。ロゴ、会社名、商品名、ボトルのデザインは、その会社のもので、使わない。", "その会社との提携は、主張も、示唆もしない。", "「手描きの枠に光る物を入れて、ブロックのように積み、手書きの名前と植物の小枝を添える」という構図は、一般的な描き方で、私たち自身の内容で描ける。"], "reuse": "オリジナルのポスター:あなたの影絵を、配色の色で、手描きの枠 5 つに入れ、5 つの階層の名前を付ける(草案で実施)。"},
    6: {"what": "同じ会社のボトルとグラスを、斜めに散らした、真上からの写真。色は反転。暗い机に長い影。ボトルの商品名が読める。", "findings": ["同じ会社の商品と名前。使わない。", "配色(鮮やかな水色、橙、桃色、青と、暗い暖色の灰)と、斜めの長い影は、着想だけ。36 色の配色が、その範囲を、すでに含む。"], "reuse": "暗い地に、光る色、という一般的な着想のほかは、無し。"}}

RULES = ["no sexualised image is embedded or reused", "no third-party logo, brand, product name or trademark statement is used; no affiliation is claimed", "a third-party photograph stays third-party when its colours are changed", "an idea (a composition, a palette, a technique) may be borrowed; a picture or a text may not", "nothing from the six pictures is stored"]


def build():
    return {"format": "poster-inspection/1", "isProvisional": True, "date": "2027-01-03 (JST)",
            "note": "Words only. No picture is stored or copied. Decisions follow the standing rules below. Where something cannot be checked (colours inverted, faint), the careful choice is taken.",
            "images": IMAGES, "rules": RULES,
            "summary": {"used": [1], "idea_only": [2, 3, 4, 5], "not_used": [2, 3, 4, 5, 6], "stored": 0, "sexualised_not_embedded": [3, 4]}}


def markdown(d):
    out = ["# ポスター画像 6 枚の検査記録(2027-01-03)", "", "言葉で読んだだけで、**画像は保存も複製もしていない**。暫定。", ""]
    for i in d["images"]:
        j = JA[i["no"]]
        out += ["## %d. %s" % (i["no"], i["decision_ja"]), "", "- **何か**:" + j["what"], "- **見つけたこと**:"]
        out += ["  - " + f for f in j["findings"]]
        out += ["- **借りるもの**:" + j["reuse"], ""]
    out += ["## 守っている線", "", "- 性的に強調した画像は、埋め込みも、再利用もしない。", "- 他の会社のロゴ、ブランド名、商品名、商標の表示は使わない。提携も主張しない。", "- 他の人の写真は、色を変えても、他の人のもの。", "- 着想(構図、配色、技法)は借りてよい。絵と文章は借りない。", "- 6 枚のどれも、保存しない。", ""]
    return "\n".join(out)


def main():
    d = build()
    (ROOT / "play/poster_inspection.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "docs/poster_inspection.md").write_text(markdown(d), encoding="utf-8")
    print("wrote play/poster_inspection.json and docs/poster_inspection.md")


if __name__ == "__main__":
    sys.exit(main())
