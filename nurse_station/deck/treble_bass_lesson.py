#!/usr/bin/env python3
"""Treble-clef and bass-clef unit for the gemFairies: original lesson text, a deterministic quiz, computed with the same clef arithmetic as the alto unit (deck/alto_clef_lesson.py).
The treble (G) clef curls around line 2, which is G4. The bass (F) clef has two dots around line 4, which is F3. Not a complete music education: one more unit and the list of units not written yet.
  python deck/treble_bass_lesson.py   # writes play/treble_bass_lesson.json"""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def _al():
    sp = importlib.util.spec_from_file_location("alto_clef_lesson", HERE / "alto_clef_lesson.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


al = _al()
LANDMARK = {"treble": "G4", "bass": "F3"}                      # the note the clef is wrapped around


def clef_info(c):
    lines, spaces = al.staff_names(c)
    n = LANDMARK[c]
    p = al.position_of(c, al.step(n))
    return {"lines": lines, "spaces": spaces, "landmark": {"note": n, "position": p, "position_name": al.position_name(p)}, "middle_c_position": al.position_of(c, al.MIDDLE_C), "middle_c_where": al.position_name(al.position_of(c, al.MIDDLE_C))}


def quiz():
    qs = []
    for c in ("treble", "bass"):
        for p in range(9):
            d = al.pitch_at(c, p)
            qs.append({"kind": "position_to_note", "clef": c, "position": p, "answer": al.name(d)[0], "full": al.name(d)})
    for c, n in (("treble", "G4"), ("treble", "B4"), ("bass", "F3"), ("bass", "D3"), ("treble", "C4"), ("bass", "C4")):
        p = al.position_of(c, al.step(n))
        qs.append({"kind": "note_to_position", "clef": c, "note": n, "answer_position": p, "answer_text": al.position_name(p)})
    for p in (0, 4, 8):
        qs.append({"kind": "treble_vs_bass", "position": p, "treble": al.name(al.pitch_at("treble", p)), "answer": al.name(al.pitch_at("bass", p)), "steps_lower": -al.shift_from("treble", "bass")})
    return qs


def lesson_text():
    return {
        "title": "ト音記号とヘ音記号を、妖精達と予習する",
        "aim": "二つの記号が、どの線を何の音と決めているかを知り、位置から音の名前を言えるようになること。",
        "steps": [
            {"n": 1, "title": "ト音記号は、第2線を「ソ(G4)」と決める", "body": "ト音記号のくるりと巻いた部分が、第2線を包んでいます。その線が G4(ソ、日本語で「ト」)。そこから上へ、下へ、アルファベットを一つずつ進めます。"},
            {"n": 2, "title": "ヘ音記号は、第4線を「ファ(F3)」と決める", "body": "ヘ音記号の二つの点が、第4線をはさんでいます。その線が F3(ファ、日本語で「ヘ」)。"},
            {"n": 3, "title": "線と間を、下から", "body": "ト音譜表は、線が E G B D F、間が F A C E(間を下から読むと FACE という言葉)。ヘ音譜表は、線が G B D F A、間が A C E G。"},
            {"n": 4, "title": "中央のドは、二つの譜表のあいだ", "body": "中央のド(C4)は、ト音譜表では下の加線1本目、ヘ音譜表では上の加線1本目に書かれます。二つを重ねたものを、大譜表といいます(ピアノの楽譜)。"},
            {"n": 5, "title": "同じ位置でも、ヘ音は12つ下", "body": "同じ位置の音は、ヘ音譜表のほうが、音の名前で12つ下(2オクターブ下げて、文字を2つ上げる)。たとえば、第1線は、ト音で E4、ヘ音で G2。"},
            {"n": 6, "title": "加線は、外へ続ける", "body": "五線の外は、加線を足して、同じ規則で数え続けます。ト音の第5線(F5)の上の間は G5、最初の加線は A5。ヘ音の第1線(G2)の下の間は F2、最初の加線は E2。"},
            {"n": 7, "title": "休み方", "body": "分からなくても大丈夫です。答えは、いつでも見られます。疲れたら、ここで休みます。急ぎません。"}],
        "fairies": {"紅": "線、間、線、間…と、下から声に出して数える。", "藍": "ト音の間は FACE。線や、ヘ音の線と間は、自分の合言葉を作ってよい。", "灰": "ト音記号はアルファベットの G、ヘ音記号は F が、飾られてできた記号。", "朱": "ピアノを想像する。右手はト音、左手はヘ音、まん中の C で出会う。"},
        "not_written_yet": ["五線と加線、音符の長さ(詳しく)", "テノール記号(子ども向けのページに短く)", "移調楽器の読み替え", "音程と音階", "和音", "記譜法の歴史(ネウマ譜から五線譜へ)"]}


def build():
    return {"format": "treble-bass-lesson/1", "isProvisional": True,
            "note": "Original lesson written from general music knowledge, using the same verified clef arithmetic as the alto unit. Not a complete music education. No text is copied and no picture is stored.",
            "model": {"pitch": "diatonic step d = 7*octave + letter (C=0..B=6), middle C = C4 = 28", "position": "0 = line 1, 1 = space 1, ..., 8 = line 5; below 0 and above 8 are ledger positions", "bottom_line_steps": {"treble": al.CLEFS["treble"], "bass": al.CLEFS["bass"]}},
            "clefs": {c: clef_info(c) for c in ("treble", "bass")},
            "grand_staff": {"middle_c": "C4", "treble_position": al.position_of("treble", al.MIDDLE_C), "bass_position": al.position_of("bass", al.MIDDLE_C), "point": "middle C is one ledger line below the treble staff and one above the bass staff: the two staves meet there"},
            "bass_vs_treble_steps_lower": -al.shift_from("treble", "bass"),
            "lesson": lesson_text(), "quiz": quiz(),
            "rules": ["no timer, no streak, no score against others, no pressure: a rest is always offered", "answers can always be shown", "the fairies are characters of the game; no real person speaks", "music study only: not medical, legal or financial advice"]}


def main():
    (ROOT / "play/treble_bass_lesson.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/treble_bass_lesson.json")


if __name__ == "__main__":
    main()
