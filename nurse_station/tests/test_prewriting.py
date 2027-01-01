import copy
import importlib.util
import json
import pathlib
import subprocess
import sys
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("prewriting", NS / "prewriting.py")
pw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pw)
SPEC = pw.load()
NURSE = json.loads((NS / "play/nurse_supergenesis.json").read_text(encoding="utf-8"))
DECK = json.loads((NS / "deck/deck_plan.json").read_text(encoding="utf-8"))


def test_twenty_questions_in_four_rounds_of_five_all_skippable_and_about_the_story_only():
    assert pw.check_spec(SPEC) is True and [len(b["questions"]) for b in SPEC["batches"]] == [5, 5, 5, 5]
    ids = [q["id"] for b in SPEC["batches"] for q in b["questions"]]
    assert ids == ["q%02d" % i for i in range(1, 21)] and all(q["skippable"] for b in SPEC["batches"] for q in b["questions"])
    assert [b["title"] for b in SPEC["batches"]] == ["いまの状況", "人物", "同意と題材", "進め方と休み"]
    assert "STORY and the writing plan only" in SPEC["note"] and "not a diagnosis, not advice" in SPEC["note"] and "never saved or sent anywhere" in SPEC["note"]
    blob = json.dumps(SPEC["batches"], ensure_ascii=False)
    for bad in ("病名", "薬", "診断", "症状", "うつ", "自殺", "パスワード", "住所", "電話", "メール", "本名", "年収"):
        assert bad not in blob, bad
    assert "赤い港" in SPEC["batches"][0]["questions"][0]["text"] and "SUPERGENESIS-xlv" in SPEC["batches"][1]["questions"][0]["text"]


def test_the_session_gives_five_questions_at_a_time_and_then_stops():
    s = pw.Session()
    seen = []
    while True:
        r = s.next_round()
        if r is None:
            break
        assert len(r["questions"]) == 5 and r["of"] == 4
        seen.append(r["round"])
    assert seen == [1, 2, 3, 4] and s.next_round() is None


def test_answers_skips_options_and_the_refusal_of_personal_or_unsafe_text():
    s = pw.Session()
    assert s.answer("q01", "2") == "ok" and s.answers["q01"] == "赤いイスタンブール" and s.answer("q01", "江戸・紀伊の港") == "ok" and s.answers["q01"] == "江戸・紀伊の港"
    assert s.answer("q02", "第4章の猫の会話を長くしたい") == "ok" and s.answer("q03", "") == "skipped" and "q03" in s.skipped and "q03" not in s.answers
    for bad in ("a" + chr(64) + "b.example", "https://example.com/x", "www.example.com", "0123456789012", "A" * 40, "x" * 201, "<b>x</b>", "line\x07bell"):
        with pytest.raises(pw.PrewritingError):
            s.answer("q02", bad)
    with pytest.raises(pw.PrewritingError):
        s.answer("q01", "どこか")                                         # not an option
    with pytest.raises(pw.PrewritingError):
        s.answer("q99", "x")
    with pytest.raises(pw.PrewritingError):
        s.answer("q02", 5)
    assert s.answers["q02"] == "第4章の猫の会話を長くしたい"


def test_saying_yes_rest_or_a_stop_word_ends_the_session_at_once():
    s = pw.Session()
    assert s.answer("q20", "はい、休む") == "rest" and s.stopped == "rest" and s.next_round() is None
    memo = s.memo()
    assert "休む、と答えました。ここで止めて、休んでください。" in memo
    t = pw.Session()
    assert t.answer("q05", "q") == "stopped" and t.stopped and t.next_round() is None and "中断" in t.memo()
    u = pw.Session()
    assert u.answer("q20", "続ける") == "ok" and u.stopped is None


def test_memo_has_a_real_snapshot_the_open_decisions_and_hints_and_is_not_a_diagnosis():
    s = pw.Session()
    s.answer("q01", "赤いイスタンブール")
    s.answer("q12", "報告の字幕だけ")
    s.answer("q16", "はい")
    s.answer("q18", "4回に分ける")
    memo = s.memo()
    snap = pw.status_snapshot()
    assert snap["chapters_written"] == ["ch1", "ch2", "ch3", "ch4", "ch5", "ch6", "ch7", "ch8"] and snap["clicks_written"] == 200 and snap["clicks_total"] == 200 and snap["chapters_outlined"] == []
    assert snap["verified"] == 0 and snap["sources_opened"] == 0 and snap["claims"] > 0 and snap["ch7_title"] == "いたわり: 赤い港の姿"
    for needle in ("診断でも、助言でも、あなたについての分析でもありません", "書き出し済み: ch1、ch2、ch3、ch4、ch5、ch6、ch7、ch8(200 / 200クリック)", "骨子だけ: なし", "**検証済み0**", "舞台は赤いイスタンブール", "江戸の外科医の話の量: 報告の字幕だけ", "25クリックのまま", "検証済みの主張は、まだ0件", "## 決めていないこと"):
        assert needle in memo, needle
    assert "q01 第7章の題「赤い港」は、どの港を指しますか? → 赤いイスタンブール" in memo and "(未回答)" in memo
    for bad in ("あなたは", "傾向", "性格", "病", "診断します"):
        assert bad not in memo.replace("診断でも、助言でも、あなたについての分析でもありません", ""), bad


def test_the_interactive_loop_asks_five_at_a_time_and_never_overwrites_a_file(tmp_path):
    out = tmp_path / "memo.md"
    lines, inputs = [], iter(["2", "a", "", "b", "c"] + [""] * 15)
    pw.run(pw.Session(), lambda prompt: next(inputs), lines.append, str(out))
    text = "\n".join(lines)
    assert text.count("[1 / 4]") == 1 and text.count("[4 / 4]") == 1 and out.exists() and "# 第7章" in out.read_text(encoding="utf-8")
    assert [l for l in lines if l.startswith("q") and " " in l][:5][0].startswith("q01")
    with pytest.raises(pw.PrewritingError):
        pw.run(pw.Session(), lambda p: "q", lines.append, str(out))                       # the file exists now
    assert out.read_text(encoding="utf-8").count("# 第7章") == 1


def test_a_refused_answer_asks_again_and_q_stops_in_the_real_terminal_flow(tmp_path):
    feed = "https://x.example\n2\nq\n"
    r = subprocess.run([sys.executable, "-I", str(NS / "prewriting.py")], input=feed, capture_output=True, text=True, timeout=60, cwd=str(tmp_path))
    assert r.returncode == 0 and "not accepted" in r.stdout and "赤いイスタンブール" in r.stdout and "中断" in r.stdout and len([l for l in r.stdout.splitlines() if l.startswith("q01 ")]) == 2
    assert not list(tmp_path.iterdir())                                                     # nothing was written without --out
    r2 = subprocess.run([sys.executable, "-I", str(NS / "prewriting.py")], input="", capture_output=True, text=True, timeout=60, cwd=str(tmp_path))
    assert r2.returncode == 1 and "何も保存していません" in r2.stdout


def test_the_nurse_is_a_fictional_character_who_cannot_execute_and_asks_in_four_rounds():
    assert NURSE["fictional"] is True and NURSE["canExecute"] is False and NURSE["name"] == "ナース SUPERGENESIS-xlv" and NURSE["gem"] == "gemBlue"
    assert "not the owner and not any real person" in NURSE["note"] and "does not diagnose" in NURSE["note"] and "asks before anything is written" in NURSE["note"]
    assert {"診断をしない", "医療の助言をしない", "答えを保存しない"} <= set(NURSE["limits"])
    r = NURSE["ch7_interview"]["rounds"]
    assert [x["round"] for x in r] == [1, 2, 3, 4] and all(len(l["text"]) <= 60 for x in r for l in x["lines"]) and "休んでよいのです" in r[3]["lines"][1]["text"]
    assert "答えは、ここに残しません" in NURSE["ch7_interview"]["after"]["text"] and "まだ一枚もない" in NURSE["wall"]
    assert [x["lines"][0]["text"] for x in r] == [b["intro"] for b in SPEC["batches"]]


def test_chapter_7_is_retitled_and_its_outline_points_at_the_interview():
    s7 = DECK["sections"][6]
    assert s7["title"] == "いたわり: 赤い港の姿" and s7["detail"] == "detailed" and "ナース SUPERGENESIS-xlv" in s7["planned"]["interview"] and "play/ch7_prewriting.json" in s7["planned"]["interview"]
    assert "赤い港" in s7["planned"]["note"] and "memo" in s7["planned"]["inputs"] and DECK["characters"]["nurse_sg"].startswith("ナース SUPERGENESIS-xlv(架空")
    md = (NS / "deck/storyboard.md").read_text(encoding="utf-8")
    assert "いたわり: 赤い港の姿" in md
    log = json.loads((NS / "play/travel_log.json").read_text(encoding="utf-8"))
    assert log["legs"][6]["port"] == "赤い港(予定)" and "赤い灯り" in log["legs"][6]["log"][0]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["batches"].pop(), "four rounds"), (lambda s: s["batches"][0]["questions"].pop(), "five questions"), (lambda s: s["batches"][1]["questions"][0].update(skippable=False), "skippable"),
    (lambda s: s["batches"][2]["questions"][0].update(text="あ" * 81), "skippable text"), (lambda s: s["batches"][0]["questions"][0]["options"].extend(["x", "y"]), "2-5 options"),
    (lambda s: s["batches"][3]["questions"][4]["options"].pop(0), "rest check"), (lambda s: s["batches"][0]["questions"][0].update(id="q99"), "q01..q20"),
    (lambda s: s.update(note="Twenty questions"), "must state"),
])
def test_the_spec_checker_rejects_broken_specs(edit, needle):
    s = copy.deepcopy(SPEC)
    edit(s)
    with pytest.raises(pw.PrewritingError, match=needle):
        pw.check_spec(s)
