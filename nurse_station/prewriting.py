#!/usr/bin/env python3
"""The Nurse SUPERGENESIS-xlv's pre-writing interview for chapter 7: 20 questions, 5 at a time, and a memo.

  python nurse_station/prewriting.py                interactive: five questions per round; press Enter to skip; q stops at once
  python nurse_station/prewriting.py --out memo.md  also write the memo to a NEW file (never overwrites); the raw answers are not saved anywhere else

Answers live in memory only. Nothing is sent anywhere. The memo is a tidy summary, a snapshot of the project and a list of open decisions:
it is not a diagnosis, not advice and not an analysis of the person. Offline; standard library only."""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEXT_MAX = 200
EMAIL = re.compile(r"\S+@\S+")
URL = re.compile(r"https?://|www\.", re.I)
LONG_DIGITS = re.compile(r"\d{9,}")
KEYISH = re.compile(r"[A-Za-z0-9_\-+/=]{32,}")
MARKUP = re.compile(r"[<>\x00-\x08\x0b-\x1f]")


class PrewritingError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or HERE / "play/ch7_prewriting.json").read_text(encoding="utf-8"))


def check_spec(s):
    if s.get("format") != "prewriting-questions/1" or s.get("isProvisional") is not True:
        raise PrewritingError("not a provisional prewriting-questions/1")
    for needle in ("STORY and the writing plan only", "Every question can be skipped", "never saved or sent anywhere", "not a diagnosis, not advice", "'yes, rest' stops the session at once"):
        if needle not in s["note"]:
            raise PrewritingError("note must state: " + needle)
    if s["rounds"] != 4 or s["per_round"] != 5 or len(s["batches"]) != 4:
        raise PrewritingError("four rounds of five")
    ids = []
    for b in s["batches"]:
        if len(b["questions"]) != 5 or not b["intro"]:
            raise PrewritingError("five questions and an intro per round")
        for q in b["questions"]:
            ids.append(q["id"])
            if not 1 <= len(q["text"]) <= 80 or q["skippable"] is not True or q["kind"] not in ("text", "choice"):
                raise PrewritingError("%s: a short, skippable text or choice question" % q["id"])
            if q["kind"] == "choice" and not 2 <= len(q.get("options", [])) <= 5:
                raise PrewritingError("%s: 2-5 options" % q["id"])
    if ids != ["q%02d" % i for i in range(1, 21)]:
        raise PrewritingError("q01..q20 in order")
    last = s["batches"][3]["questions"][4]
    if last["id"] != "q20" or "はい、休む" not in last["options"]:
        raise PrewritingError("question 20 is the rest check")
    return True


class Session:
    """One interview. `next_round()` gives five questions; `answer()` and `skip()` record in memory; a 'yes, rest' answer to q20, or a stop word, ends it at once."""

    def __init__(self, spec=None):
        self.spec = spec or load()
        check_spec(self.spec)
        self.round = 0
        self.answers = {}
        self.skipped = set()
        self.stopped = None
        self.by_id = {q["id"]: q for b in self.spec["batches"] for q in b["questions"]}

    def next_round(self):
        if self.stopped or self.round >= self.spec["rounds"]:
            return None
        b = self.spec["batches"][self.round]
        self.round += 1
        return {"round": self.round, "of": self.spec["rounds"], "title": b["title"], "intro": b["intro"], "questions": [dict(q) for q in b["questions"]]}

    def stop(self, why="stopped"):
        self.stopped = why

    def skip(self, qid):
        self._q(qid)
        self.answers.pop(qid, None)
        self.skipped.add(qid)

    def answer(self, qid, value):
        q = self._q(qid)
        if not isinstance(value, str):
            raise PrewritingError("an answer is text")
        v = value.strip()
        if v.lower() in self.spec["stop_words"]:
            self.stop("stopped by the person")
            return "stopped"
        if v == "":
            self.skip(qid)
            return "skipped"
        if len(v) > TEXT_MAX or MARKUP.search(v) or EMAIL.search(v) or URL.search(v) or LONG_DIGITS.search(v) or KEYISH.search(v):
            raise PrewritingError("not accepted: up to %d plain characters, no links, addresses, long numbers or key-like strings" % TEXT_MAX)
        if q["kind"] == "choice":
            if v.isdigit() and 1 <= int(v) <= len(q["options"]):
                v = q["options"][int(v) - 1]
            elif v not in q["options"]:
                raise PrewritingError("choose one of the options (or its number), or leave it empty to skip")
        self.answers[qid] = v
        self.skipped.discard(qid)
        if qid == "q20" and v == "はい、休む":
            self.stop("rest")
            return "rest"
        return "ok"

    def _q(self, qid):
        if qid not in self.by_id:
            raise PrewritingError("unknown question")
        return self.by_id[qid]

    def memo(self, snapshot=None):
        return make_memo(self, snapshot if snapshot is not None else status_snapshot())


def status_snapshot(root=None):
    """A snapshot of the project read from its own files (no network)."""
    root = pathlib.Path(root or HERE)
    deck = json.loads((root / "deck/deck_plan.json").read_text(encoding="utf-8"))
    led = json.loads((root / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
    log = json.loads((root / "play/travel_log.json").read_text(encoding="utf-8"))
    secs = deck["sections"]
    written = [s["id"] for s in secs if s["detail"] == "detailed"]
    counts = {}
    for c in led["claims"]:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    return {"clicks_total": deck["deck"]["clicks"], "chapters_written": written, "chapters_outlined": [s["id"] for s in secs if s["detail"] != "detailed"],
            "clicks_written": 25 * len(written), "ch7_title": secs[6]["title"], "claims": len(led["claims"]), "verified": counts.get("verified", 0), "gaps": counts.get("search-gap", 0),
            "sources": len(led["sources"]), "sources_opened": sum(1 for s in led["sources"] if s["opened"]), "status_counts": counts, "travel_log_written": [l["id"] for l in log["legs"] if l["status"] == "written"]}


def make_memo(session, snap):
    s = session.spec
    a, sk = session.answers, session.skipped
    lines = ["# 第7章「いたわり: 赤い港の姿」執筆前のメモ", "",
             "これは、整理のためのメモです。診断でも、助言でも、あなたについての分析でもありません。答えは、このメモにしか残りません。", "", "## 現在の状況(プロジェクトの見取り図)", "",
             "- 書き出し済み: %s(%d / %dクリック)" % ("、".join(snap["chapters_written"]), snap["clicks_written"], snap["clicks_total"]),
             "- 骨子だけ: %s(第7章の題: %s)" % ("、".join(snap["chapters_outlined"]) or "なし", snap["ch7_title"]),
             "- 台帳: 主張%d、出典%d(開いた出典%d)、**検証済み%d**、空白%d。状態の内訳: %s" % (snap["claims"], snap["sources"], snap["sources_opened"], snap["verified"], snap["gaps"], "、".join("%s=%d" % kv for kv in sorted(snap["status_counts"].items()))),
             "- 航海日誌で書き出し済みの区間: %s" % "、".join(snap["travel_log_written"]), ""]
    for b in s["batches"]:
        lines += ["## " + b["title"], ""]
        for q in b["questions"]:
            ans = a.get(q["id"])
            lines.append("- %s %s → %s" % (q["id"], q["text"], ans if ans else ("(飛ばしました)" if q["id"] in sk else "(未回答)")))
        lines.append("")
    open_q = [q["id"] + " " + q["text"] for b in s["batches"] for q in b["questions"] if q["id"] not in a]
    lines += ["## 決めていないこと", ""] + (["- " + x for x in open_q] if open_q else ["- (すべて答えました)"]) + ["", "## 次の一歩の手がかり(答えから機械的に引いたもの)", ""]
    hints = []
    port = a.get("q01")
    if port:
        hints.append({"江戸・紀伊の港": "舞台は江戸・紀伊の港。宅録選手の場面と、報告の字幕を使う", "赤いイスタンブール": "舞台は赤いイスタンブール。散歩の場面(play/red_istanbul_walk.json)を使い、江戸の話は字幕にする", "別の港": "別の港。まず港の名前と色を決める", "まだ決めていない": "港は未決。第1問に戻る"}[port])
    if a.get("q12"):
        hints.append("江戸の外科医の話の量: " + a["q12"])
    if a.get("q16"):
        hints.append({"はい": "25クリックのまま", "増やす": "25より増やす(200クリックの配分の見直しが要る)", "減らす": "25より減らす(他の章に回す)"}[a["q16"]])
    if a.get("q18"):
        hints.append("ナースの問診の見せ方: " + a["q18"])
    if a.get("q15"):
        hints.append("台帳で先に開く出典の候補: " + a["q15"])
    if a.get("q03") == "今日は休む":
        hints.append("今日は休む。メモはここで止めてよい")
    hints.append("検証済みの主張は、まだ0件。第7章の事実は、すべて『報告あり・未確認』の字幕で出す" if snap["verified"] == 0 else "検証済みの主張が増えた。台帳を見直す")
    lines += ["- " + h for h in hints]
    if session.stopped == "rest":
        lines += ["", "## 休み", "", "休む、と答えました。ここで止めて、休んでください。続きは、いつでも。"]
    elif session.stopped:
        lines += ["", "## 中断", "", "途中で止めました。続きは、いつでも。"]
    return "\n".join(lines) + "\n"


def run(session, input_fn, print_fn, out=None):
    """Interactive loop. `input_fn` and `print_fn` are injectable so the loop can be tested."""
    print_fn("ナース SUPERGENESIS-xlv です。書く前に、二十の問いをします。五つずつ。答えたくない問いは、Enter で飛ばしてください。q で、いつでも止められます。")
    while True:
        r = session.next_round()
        if r is None:
            break
        print_fn("\n[%d / %d] %s: %s" % (r["round"], r["of"], r["title"], r["intro"]))
        for q in r["questions"]:
            opts = ("  選択肢: " + " / ".join("%d:%s" % (i + 1, o) for i, o in enumerate(q["options"]))) if q["kind"] == "choice" else ""
            while True:
                print_fn("%s %s%s" % (q["id"], q["text"], opts))
                try:
                    res = session.answer(q["id"], input_fn("> "))
                except PrewritingError as e:
                    print_fn("  (" + str(e) + ")")
                    continue
                break
            if res in ("stopped", "rest"):
                break
        if session.stopped:
            break
    memo = session.memo()
    print_fn("\n" + memo)
    if out:
        p = pathlib.Path(out)
        if p.exists():
            raise PrewritingError("the output file already exists; it is never overwritten")
        p.write_text(memo, encoding="utf-8")
        print_fn("メモを書きました: " + str(p))
    return memo


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out = None
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    try:
        run(Session(), input, print, out)
    except (EOFError, KeyboardInterrupt):
        print("\n中断しました。何も保存していません。")
        return 1
    except PrewritingError as e:
        print("error:", e)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
