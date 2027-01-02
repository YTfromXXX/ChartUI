#!/usr/bin/env python3
"""Alto-clef lesson for the gemFairies: a reference implementation of clef arithmetic, original lesson text and a deterministic quiz. Original writing from general music knowledge; no article text is copied and no picture is stored.
A pitch is a DIATONIC STEP number d = 7 * octave + letter (C=0, D=1, E=2, F=3, G=4, A=5, B=6); middle C = C4 = 28. A staff position p counts from the bottom line: 0 = line 1, 1 = first space, 2 = line 2, ... 8 = line 5 (ledger positions are below 0 or above 8).
A clef fixes the step of the bottom line. A C clef on line L puts middle C (28) on that line: bottom = 28 - 2 (L - 1). Treble: bottom line E4 (30). Bass: bottom line G2 (18).
Not a complete music education: this is one unit (the alto clef) and the list of units that are not written yet.
  python deck/alto_clef_lesson.py   # writes play/alto_clef_lesson.json"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
LETTERS = "CDEFGAB"
MIDDLE_C = 28
FAIRIES = ("紅", "藍", "灰", "朱")
CLEFS = {"treble": 30, "bass": 18, "soprano": MIDDLE_C, "mezzo-soprano": MIDDLE_C - 2, "alto": MIDDLE_C - 4, "tenor": MIDDLE_C - 6, "baritone": MIDDLE_C - 8}
C_CLEF_LINE = {"soprano": 1, "mezzo-soprano": 2, "alto": 3, "tenor": 4, "baritone": 5}


def name(d):
    return "%s%d" % (LETTERS[d % 7], d // 7)


def step(note):
    return 7 * int(note[1:]) + LETTERS.index(note[0])


def pitch_at(clef, p):
    return CLEFS[clef] + p


def position_of(clef, d):
    return d - CLEFS[clef]


def staff_names(clef):
    lines = [name(pitch_at(clef, p)) for p in range(0, 9, 2)]
    spaces = [name(pitch_at(clef, p)) for p in range(1, 8, 2)]
    return lines, spaces


def c_line(clef):
    """The line (1 = bottom) that middle C sits on, or None if middle C is not on a line of this clef."""
    p = position_of(clef, MIDDLE_C)
    return p // 2 + 1 if p % 2 == 0 and 0 <= p <= 8 else None


def shift_from(src, dst):
    """How many diatonic steps lower (negative) the same staff position sounds in dst than in src."""
    return CLEFS[dst] - CLEFS[src]


def position_name(p):
    """A spoken name for a staff position: line 1..5, space 1..4 or a ledger position."""
    if 0 <= p <= 8:
        return "line %d" % (p // 2 + 1) if p % 2 == 0 else "space %d" % (p // 2 + 1)
    return "%d below line 1" % (-p) if p < 0 else "%d above line 5" % (p - 8)


def quiz():
    """Deterministic questions with computed answers: position -> note, note -> position, and reading the same position in treble versus alto."""
    qs = []
    for p in range(0, 9):
        d = pitch_at("alto", p)
        qs.append({"kind": "alto_position_to_note", "position": p, "ask": "alto clef, %s: which letter?" % position_name(p), "answer": name(d)[0], "full": name(d)})
    for note in ("C4", "G4", "F3", "D4", "B3"):
        p = position_of("alto", step(note))
        qs.append({"kind": "alto_note_to_position", "note": note, "ask": "where is %s in the alto clef?" % note, "answer_position": p, "answer_text": position_name(p)})
    for p in (0, 4, 8):
        qs.append({"kind": "treble_vs_alto", "position": p, "ask": "%s: treble says %s; what does the alto clef say?" % (position_name(p), name(pitch_at("treble", p))), "answer": name(pitch_at("alto", p)), "steps_lower": -shift_from("treble", "alto")})
    return qs


VIOLA_OPEN_STRINGS = ("C3", "G3", "D4", "A4")                      # the viola's four strings, lowest first (tuned in fifths)


def viola_strings():
    return [{"string": n, "position": step(n) - CLEFS["alto"], "position_name": position_name(step(n) - CLEFS["alto"]), "on_a_space": (step(n) - CLEFS["alto"]) % 2 == 1} for n in VIOLA_OPEN_STRINGS]


def lesson_text():
    return {
        "title": "アルト譜表(ハ音記号・第3線)を、妖精達と予習する",
        "aim": "五線の上の位置から、音の名前が言えるようになること。",
        "steps": [
            {"n": 1, "title": "ハ音記号は、「ここが中央のド(C4)」の目印", "body": "ハ音記号の中央のくぼみが挟む線が、中央のド(C4)です。アルト譜表は、それが第3線です。"},
            {"n": 2, "title": "下から、線は F A C E G、間は G B D F", "body": "第1線は F3、第2線は A3、第3線は C4、第4線は E4、第5線は G4。間は、下から G3、B3、D4、F4。線も間も、一つ上がるごとに、アルファベットが一つ進みます。"},
            {"n": 3, "title": "ト音記号と読み比べる", "body": "同じ位置の音は、アルト譜表ではト音記号より、音の名前で6つ(1オクターブより1つ少ない、7度)下です。ヘ音記号とは、6つ上です。"},
            {"n": 4, "title": "どんなときに使う?", "body": "ヴィオラ、アルト・トロンボーンなどの中くらいの高さの楽器で使われます。加線が増えすぎないように、記号が線の上を動いて、楽器の声の高さに合わせます。"},
            {"n": 5, "title": "目印から読む", "body": "毎回、下から数えません。目印は3つ。中央のド(C4、第3線)、いちばん上の線(G4)、いちばん下の線(F3)。ほかの音は、目印から1〜2歩として読みます。"},
            {"n": 6, "title": "ヴィオラの4本の弦は、すべて「間」", "body": "ヴィオラの弦は、低い方から C3、G3、D4、A4。アルト譜表では、C3 は譜表のずっと下の間、G3 は第1間、D4 は第3間、A4 は第5線の上の間に書かれます。"},
            {"n": 7, "title": "近道は、補助輪", "body": "ト音記号で読んだ音は、名前を1つ上の文字にして1オクターブ下げるとアルト譜表の音。ヘ音記号からは、1つ下の文字にして1オクターブ上げます。確かめるために使って、そのあとは目印に戻ります。"},
            {"n": 8, "title": "休み方", "body": "分からなくても大丈夫です。答えは、いつでも見られます。疲れたら、ここで休みます。急ぎません。"}],
        "fairies": {"紅": "位置を声に出して数える。「線、間、線、間…」と、下から。", "藍": "線は F A C E G、間は G B D F と、口ずさんで覚える(自分の合言葉を作ってよい)。", "灰": "ハ音記号のもとの形は「C」という文字。文字が飾られて、記号になった。", "朱": "ヴィオラの楽譜を想像する。中くらいの声の楽器が、この高さを歌う。4本の弦は、すべて間の音。"},
        "not_written_yet": ["五線と加線、音符の長さ", "ト音記号とヘ音記号の読み方", "テノール記号", "移調楽器の読み替え", "音程と音階", "和音", "記譜法の歴史(ネウマ譜から五線譜へ)"]}


def build():
    lines, spaces = staff_names("alto")
    return {"format": "alto-clef-lesson/1", "isProvisional": True,
            "note": "Original lesson written from general music knowledge. Not a complete music education: one unit plus a list of units not written yet. No article text is copied and no picture is stored. The source article named by the owner could not be read when this was written; after the owner allowed the site it was read once (2027-01-02) only to cross-check facts, not stored, and two steps (landmarks, the viola strings) were added in the lesson's own words.",
            "model": {"pitch": "diatonic step d = 7*octave + letter (C=0..B=6), middle C = C4 = 28", "position": "0 = line 1, 1 = space 1, ..., 8 = line 5", "bottom_line_steps": CLEFS, "c_clef_line": C_CLEF_LINE},
            "alto": {"lines_bottom_to_top": lines, "spaces_bottom_to_top": spaces, "middle_c_on_line": c_line("alto"), "landmarks": {"middle": "C4", "top_line": "G4", "bottom_line": "F3"}, "viola_open_strings": viola_strings()},
            "conversions": {"alto_vs_treble_steps_lower": -shift_from("treble", "alto"), "alto_vs_bass_steps_higher": shift_from("bass", "alto")},
            "all_clefs": {c: {"lines": staff_names(c)[0], "spaces": staff_names(c)[1], "middle_c_on_line": c_line(c)} for c in CLEFS},
            "lesson": lesson_text(), "quiz": quiz(),
            "rules": ["no timer, no streak, no score against others, no pressure: a rest is always offered", "answers can always be shown", "the fairies are characters of the game; no real person speaks", "music study only: not medical, legal or financial advice"]}


def main():
    (ROOT / "play/alto_clef_lesson.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/alto_clef_lesson.json")


if __name__ == "__main__":
    main()
