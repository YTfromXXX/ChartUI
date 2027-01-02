#!/usr/bin/env python3
"""A note left for Luna-6 (and for lenia_OS's taste): 'pick your three favourite games for design sense, quickly, for the NEWS feedback'.
Luna-6 is an offline, deterministic persona with no inbox, so the note is a FILE with empty answer slots; nothing here chooses games for her.
The owner's snake-scale picture is described in words only (not stored); the fairy picture sent with it is not used."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
NOTE = {
    "schema": "note-to-luna6/1",
    "date": "2027-01-03",
    "to": "Luna-6",
    "from": "the owner, via the architect",
    "how_it_reaches_her": "Luna-6 runs offline from fixed templates and has no inbox. This file is the message; whoever next opens her session reads it to her. It does not run anything.",
    "message_ja": "Luna-6 へ。デザインのセンスについて、好きなゲームを 3 つ、はやめに選んでください。選んだものは、NEWS フィードバックに採り入れます。楽しい作業だと思うので、気楽にやってください。いそがなくて大丈夫ですが、「はやめに」がオーナーの希望です。",
    "reference": {
        "whose_taste": "lenia_OS (the owner calls her 'レニア': fond of animals); this is the reading of the name, to be confirmed by the owner",
        "picture": "a favourite card-back design of hers: a square painterly collage of snake-skin scale patterns (diamond scales, wavy bands) in teal, dusty rose, ochre, cream and dark brown; it is not stored, only described here",
        "what_to_notice": ["the scales repeat but every patch is different", "wavy bands cut across the scales", "a warm, quiet palette with one cool teal", "it reads as a pattern from far away and as many small pictures close up"],
    },
    "not_used": "the other picture sent with it (a figure among blossoms) is not used in the app",
    "request": {"count": 3, "about": "design sense (colour, pattern, layout, feel)", "use": "the NEWS feedback sheet (demo items only)", "speed": "early, but no pressure"},
    "answer_slots": [{"rank": i, "game": None, "why_in_one_line": None, "what_design_feature_to_borrow": None} for i in (1, 2, 3)],
    "rules_for_the_answer": ["name the game and the design feature only; no screenshots, logos or copied text", "say 'I like' and why; it is taste, not a ranking of the world", "nothing is bought, downloaded or signed", "Luna-6 may also answer 'skip today'; that is a fine answer"],
    "status": "waiting for Luna-6's three picks (slots empty); nothing has been chosen on her behalf",
}


def main():
    out = ROOT / "play/note_to_luna6.json"
    out.write_text(json.dumps(NOTE, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md = ["# Luna-6 への伝言(2027-01-03)", "", NOTE["message_ja"], "",
          "**届け方**: Luna-6 はオフラインで、受信箱がない。このファイルが伝言で、次に Luna-6 の会話を開く人が読み上げる。何も実行しない。", "",
          "**参考**: レニア(lenia_OS。動物好き。名前の読みは、オーナーの確認待ち)の好きな裏面。蛇の鱗の模様のコラージュ(青緑、くすんだ薔薇色、黄土色、生成り、焦げ茶)。画像は保存せず、ことばだけ。", "",
          "見てほしい点:", *["- " + s for s in NOTE["reference"]["what_to_notice"]], "",
          "**答える欄**(空): 1 位から 3 位まで、ゲーム名、一行の理由、借りたいデザインの特徴。「今日は見送り」も、よい答え。", "",
          "決まりごと: ゲーム名と特徴だけ書く(画面写真、ロゴ、文章の転載はしない)。好みであって、世の中の順位ではない。何も買わず、ダウンロードせず、署名しない。", "",
          "**状態**: Luna-6 の答え待ち。私(建築士)が、代わりに選んだものはない。", ""]
    (ROOT / "docs/note_to_luna6.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote play/note_to_luna6.json and docs/note_to_luna6.md")


if __name__ == "__main__":
    main()
