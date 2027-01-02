#!/usr/bin/env python3
"""Design record for the fairy travel log (FairyLifeGame): face types on a honeycomb, the MR hairdresser role, the MR audience stage, a passenger-only travel solitaire with invented NEWS,
the look of the FIKU soldiers and the weather caster, and the fairies' wigs and clothes. A DESIGN only: nothing here reads a camera, a map, a live feed or the news.
Six pictures the owner sent are described in words and not stored; four of them show sexualised figures or real people and are not used."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

FACE_TYPES = ["卵型", "丸型", "面長型", "ハート型", "ベース型", "逆三角形型"]      # the six basic types named in the article the owner had read (Perfect Corp's blog)
D = {
    "schema": "fairy-travel-design/1", "date": "2027-01-03", "status": "design only; nothing is built from live data",
    "honeycomb": {"idea": "six face types around a centre cell 'あなた' make seven hexagons: the honeycomb love", "cells": FACE_TYPES, "centre": "あなた(じぶん)",
                  "rules": ["no type is ranked above another: each is a nice personality (the article calls one 'ideal'; this game does not)", "a type is drawn as a plain outline symbol, never from a real face",
                            "a marketing phrase such as 'more accurate than a professional' is quoted as 'it says'"]},
    "diagnosis_flow": {"in_game": ["choose a fairy's outline symbol or answer three questions about the drawn outline", "see which wig shapes the story suggests (taste, not a rule)", "try it on the drawn fairy in the MR room"],
                       "real_camera": "not built. If ever added: the player's own choice each time, on the device only, nothing stored or sent, off at any time, adults only, no third-party face-analysis kit without the maker's agreement"},
    "roles": {
        "mr_hairdresser": {"who": "an adult customer who downloaded SonnetBrowser (a special guest role in the game)", "does": "arranges wigs on the drawn fairies in the MR room; suggests by face-type taste", "never": "no real hair service, no hair or skin advice, no selling, no prices"},
        "mr_audience_stage": {"what": "a fashion-show style stage where the drawn models wear wigs one after another", "live_relay": "a live relay of a real show needs the organiser's and every model's consent; the prototype uses our own drawn models only", "rest": "always available"},
    },
    "achievement": {"steps": ["choose a face type", "pick a wig", "pick clothes", "try on in the MR room", "put the fairy on the stage", "rest and look back"], "measure": "how many of the six steps were done, counted on the device",
                    "smartphone_trial": "by choice, anonymous, aggregate counts only; no ranking of people; nothing sent without a clear yes"},
    "travel_log": {
        "motto": "誰が、誰と、いつ、どこへ行き、何を買うか", "slots": ["誰が", "誰と", "いつ", "どこへ", "何を買うか"],
        "solitaire": "five slots are filled by placing invented NEWS cards that fit; a wrong card just goes back; no timer, no score pressure",
        "car_navigation": {"integration": "not possible from here: a real navigation app is a third party's product and nothing here can reach it",
                           "safety_rule": "a game screen is never shown to a driver: the page opens only after the player says 'I am a passenger or the car is stopped'; otherwise it shows only the rest sign", "later": "a share link a passenger can open"},
        "buying": "in-game points only; no payment, no reminder, no pressure"},
    "news_humour": {"rule": "every item is an invented DEMO; no real person is named or made a character, and no real event is claimed (this design cannot read today's news and will not invent facts about real people)",
                    "tone": "gentle, a little silly, about things and places, never about a person's body or beliefs",
                    "samples": ["雲の上に ゴルフコースを つくると 言った 社長さん。妖精は「ボールは 雨に なるよ」と わらった。(デモ)", "氷の島に 旗を たてた 旅人。旗は 風で くるくる まわって、ほうこうを おしえて くれた。(デモ)", "おおきな国の 天気予報。あしたは、お菓子が 少し ふる でしょう。(デモ)"]},
    "look": {"fiku_soldiers": "original small soldiers in a soft, toy-like 3D look: round helmets, big friendly eyes, simple shapes; they march in FIKU lines (LINE, CIRCLE, CROSS ...)",
             "weather_caster": "an original caster fairy in a warm, cinematic look: a big sky behind, soft light; a calm voice (text only here)", "note": "styles only; no existing character, studio or actor is copied"},
    "fairy_dressing": {"wigs": "sculptural wigs in the spirit of hair art: big bows, flowers, waves, ribbons, colours from our palette (idea from two third-party photos, not stored)",
                       "clothes": "flower crowns, leaf capes, scarves, coats; every fairy fully and plainly dressed", "never": ["nudity or sexualised poses", "a real person's likeness", "a child-like figure in any suggestive way"]},
    "pictures": {"stored": False, "records": [
        {"n": 1, "shows": "a layered collage: cherry blossoms, a real person in a pink checked outfit, a train interior, an upside-down sexualised fairy, butterflies, a 'SOLITAIRE CODE' title", "use": "layered translucent panels and the title idea only"},
        {"n": 2, "shows": "the same fairy over a car dashboard with a photo of a real man", "use": "none"},
        {"n": 3, "shows": "hair art: an orange fringe with large brown bows and a white lace collar", "use": "idea only: sculptural wig"},
        {"n": 4, "shows": "hair art: yellow waves and flowers with green and blue ribbons on a mannequin head", "use": "idea only: sculptural wig"},
        {"n": 5, "shows": "a tour company's chat assistant screen with the same fairy and a product device", "use": "idea only: an 'ask anything' chat with three suggested questions"},
        {"n": 6, "shows": "the owner's memory-card style design: 12 qubit, S1, Botanical CRN Card, a wig head with a blue bird", "use": "idea: a card face for the BCRN_File"}],
        "not_used_why": "sexualised figures and real people's photos are not used anywhere in the app; third-party artwork and interfaces stay third-party"},
    "open_for_owner": ["a name for the honeycomb page", "which wig shape comes first", "whether the passenger-only rule is right for the travel log"],
}


def main():
    (ROOT / "play/fairy_travel_design.json").write_text(json.dumps(D, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    md = ["# 妖精の旅行記 設計(下書き)", "", "**設計だけ**。カメラ、地図、生中継、ニュースは、何も読んでいない。", "", "## ハニカムラブ(顔型)",
          "中心の「あなた」のまわりに、6 つの顔型(" + "、".join(FACE_TYPES) + ")で、7 つの六角形。" , "- どの型も、上下をつけない。すてきな個性として扱う。", "- 顔型は、絵の記号で表す。実在の顔は使わない。", "- 「プロより正確」のような宣伝の言葉は、「と書いてある」と引用する。", "",
          "## 役割", "- **MR 管理美容師**(SonnetBrowser を入れた大人のお客様用の役):MR の部屋で、絵の妖精に、ウィッグを合わせる。本物の施術、髪や肌の助言、販売、値段はない。", "- **MR 観客のステージ**:絵のモデルが、次々にウィッグをつけて歩く。本物のショーの生中継は、主催者と全モデルの同意が先。今は、自分たちの絵のモデルだけ。", "",
          "## 達成度と、スマホでの試し", "6 つの段階(顔型、ウィッグ、服、MR で試す、ステージ、ふりかえり)のうち、いくつ できたかを、端末の中で数える。試しは、任意、匿名、合計だけ。人の順位はつけない。", "",
          "## 旅行記ソリティア(カーナビには つながない)", "モットー: **誰が、誰と、いつ、どこへ行き、何を買うか**。5 つの枠に、合う NEWS カードを置く。まちがえたら、戻るだけ。買うのは、ゲームの中の点だけ。",
          "- 実際のカーナビは、他社の製品で、ここからは つなげない。", "- **運転する人には、ゲームの画面を出さない。** 「同乗者、または停車中」と答えた人だけに開き、それ以外は、休みの札だけ。", "",
          "## NEWS のユーモア", "すべて、創作のデモ。実在の人の名前も、実際の出来事も、使わない(今日のニュースは読めず、実在の人について事実を作ることもしない)。"] + ["- " + s for s in D["news_humour"]["samples"]] + ["",
          "## 見た目", "- FIKU 兵隊:やわらかい おもちゃのような 3D、丸いヘルメット、大きなやさしい目。", "- お天気キャスター:暖かい映画のような光、大きな空。", "- 既存のキャラクター、スタジオ、俳優は、まねしない。", "",
          "## 妖精の飾り", "彫刻のような ウィッグ(大きなリボン、花、波、ひも)。服は、花冠、葉のマント、スカーフ、コート。**すべての妖精を、きちんと服を着た姿で。** 肌を見せる絵、実在の人の似顔、子どものような姿の不適切な描き方は、しない。", "",
          "## 送っていただいた画像(保存しない)"] + ["- %d 枚目: %s → %s" % (r["n"], r["shows"], r["use"]) for r in D["pictures"]["records"]] + ["", "## ご相談", *["- " + q for q in D["open_for_owner"]], ""]
    (ROOT / "docs/fairy_travel_design.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote play/fairy_travel_design.json and docs/fairy_travel_design.md")


if __name__ == "__main__":
    sys.exit(main())
