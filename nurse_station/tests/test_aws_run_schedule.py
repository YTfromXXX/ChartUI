import datetime
import importlib.util
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


rs = _load("deck/aws_run_schedule.py")
J = json.loads((NS / "play/aws_run_schedule.json").read_text(encoding="utf-8"))
ICS = (NS / "play/aws_run_schedule.ics").read_bytes().decode("utf-8")
MD = (NS / "docs/aws_run_day.md").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
JST = datetime.timezone(datetime.timedelta(hours=9))
UTC = datetime.timezone.utc
B = {b["id"]: b for b in J["blocks"]}
P = lambda s: datetime.datetime.fromisoformat(s)


def test_committed_files_are_what_the_builder_produces():
    assert J == rs.build() and ICS == rs.ics(J) and MD == rs.markdown(J)


def test_the_day_is_3_january_2027_a_sunday_and_the_first_shot_is_17_00_jst_which_is_08_00_utc():
    assert datetime.date(2027, 1, 3).strftime("%A") == "Sunday" and J["day"] == "2027-01-03" and J["weekday"] == "Sunday"
    first = P(J["first_shot_jst"])
    assert first == datetime.datetime(2027, 1, 3, 17, 0, tzinfo=JST) and P(J["first_shot_utc"]) == datetime.datetime(2027, 1, 3, 8, 0, tzinfo=UTC) and first.utcoffset() == datetime.timedelta(hours=9)
    assert P(J["deadline_jst"]) == datetime.datetime(2027, 1, 4, 0, 0, tzinfo=JST) and P(J["deadline_utc"]) == datetime.datetime(2027, 1, 3, 15, 0, tzinfo=UTC)          # midnight JST = 15:00 UTC
    assert "no daylight saving" in J["timezone"]


def test_every_block_converts_consistently_is_ordered_does_not_overlap_and_ends_before_the_deadline():
    prev_end = None
    for b in J["blocks"]:
        s, e = P(b["start_jst"]), P(b["end_jst"])
        assert s.astimezone(UTC) == P(b["start_utc"]) and e.astimezone(UTC) == P(b["end_utc"]) and (e - s) == datetime.timedelta(minutes=b["minutes"])
        assert s.utcoffset() == datetime.timedelta(hours=9)
        if prev_end is not None:
            assert s >= prev_end, b["id"]                                                           # no overlap, in time order
        prev_end = e
    assert prev_end <= P(J["deadline_jst"]) and P(B["stop"]["end_jst"]) == P(J["deadline_jst"])
    assert J["buffer_before_deadline_minutes"] == 30 and P(B["stop"]["start_jst"]) == datetime.datetime(2027, 1, 3, 23, 30, tzinfo=JST)


def test_nothing_is_scheduled_for_a_shot_before_17_00_and_the_two_shots_come_first():
    runs = [b for b in J["blocks"] if b["kind"] == "run"]
    assert [b["id"] for b in runs] == ["run1", "run2"] and all(P(b["start_jst"]) >= P(J["first_shot_jst"]) for b in runs)
    assert all(P(b["start_jst"]) < P(J["first_shot_jst"]) for b in J["blocks"] if b["kind"] == "prepare")
    fb = [b for b in J["blocks"] if b["kind"] == "fallback"]
    assert [P(b["start_jst"]).hour for b in fb] == [19, 21, 23] and all(P(b["start_jst"]) >= P(B["sign"]["start_jst"]) for b in fb)
    assert "--tag flower" in B["run1"]["what"] and "--tag snake" in B["run2"]["what"] and "--tag sim" in B["check"]["what"]
    for a, b in (("run1", "run2"), ("run2", "sign"), ("sign", "report")):
        assert P(B[a]["end_jst"]) == P(B[b]["start_jst"])                                           # the first day's plan is back to back


def test_the_plan_promises_nothing_it_cannot_and_keeps_secrets_out():
    assert "a device being available at 17:00" in J["not_promised"] and "a shot duration of 0.03 s (it cannot be set)" in J["not_promised"]
    assert "Claude cannot connect to AWS and runs nothing" in J["note"] and "No payment reminder, no pressure" in J["note"]
    assert "署名するのは、あなた(Claude は署名しない)" in B["sign"]["what"] and "鍵と口座の情報は、見せない" in B["report"]["what"]
    txt = json.dumps(J, ensure_ascii=False) + ICS + MD
    for pat in ("AKIA", "@gmail", "@icloud", "BEGIN PRIVATE", "arn:aws:braket", "sk-", "ATTENDEE", "ORGANIZER", "mailto:"):
        assert pat not in txt
    assert J["cost"]["two_tasks_usd"] == 0.92 and J["cost"]["two_tasks_yen_at_159_2"] == round(0.92 * 159.2) == 146 and J["cost"]["per_task_usd"] == 0.46


def test_the_calendar_file_is_well_formed_and_matches_the_blocks():
    assert ICS.endswith("\r\n") and "\n" not in ICS.replace("\r\n", "") and ICS.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n")
    lines = ICS.split("\r\n")[:-1]
    assert all(len(l.encode("utf-8")) <= 75 for l in lines)                                        # folded at 75 octets
    unfolded = re.sub(r"\r\n ", "", ICS)
    assert unfolded.count("BEGIN:VEVENT") == unfolded.count("END:VEVENT") == len(J["blocks"]) == 10 and unfolded.count("BEGIN:VALARM") == 10 and unfolded.count("TRIGGER:-PT10M") == 10
    starts = re.findall(r"DTSTART:(\d{8}T\d{6}Z)", unfolded)
    ends = re.findall(r"DTEND:(\d{8}T\d{6}Z)", unfolded)
    want_s = [P(b["start_utc"]).strftime("%Y%m%dT%H%M%SZ") for b in J["blocks"]]
    want_e = [P(b["end_utc"]).strftime("%Y%m%dT%H%M%SZ") for b in J["blocks"]]
    assert starts == want_s and ends == want_e and starts[2] == "20270103T080000Z"
    uids = re.findall(r"UID:(\S+)", unfolded)
    assert len(set(uids)) == 10 and all(re.fullmatch(r"sonnetbrowser-aws-run-20270103-[a-z0-9]+", u) for u in uids) and "@" not in "".join(uids)          # no address-like text in the file
    assert "SUMMARY:AWS: 実機 1 回目(花)" in unfolded and "SUMMARY:AWS: 今日の終了(余裕 30 分)" in unfolded


def test_folding_never_splits_a_character_and_round_trips():
    for s in ("DESCRIPTION:" + "あ" * 60, "X:" + "a" * 200, "Y:" + "日本語とEnglishの混在" * 12):
        f = rs.fold(s)
        assert all(len(part.encode("utf-8")) <= 75 for part in f.split("\r\n"))
        assert f.replace("\r\n ", "") == s
    assert rs.esc("a,b;c\\d\ne") == "a\\,b\\;c\\\\d\\ne"


def test_the_markdown_table_has_every_block_with_jst_and_utc_and_the_deadline():
    for b in J["blocks"]:
        assert b["title"] in MD and P(b["start_utc"]).strftime("%H:%M") in MD
    assert "| 17:00〜17:15 | 08:00 | 実機 1 回目(花) |" in MD and "期限は、**今夜 24:00**" in MD and "16:30 と 18:00 に予約しました" in MD and "数字は、元の会話に持ってきてください" in MD and "急がない。迷ったら、止めてよい。" in MD
    r = J["reminders_to_owner"]
    assert [x["at_jst"][11:16] for x in r["at"]] == ["16:30", "18:00"] and all(P(x["at_jst"]).utcoffset() == datetime.timedelta(hours=9) for x in r["at"]) and P(r["at"][0]["at_jst"]).astimezone(UTC) == datetime.datetime(2027, 1, 3, 7, 30, tzinfo=UTC) and P(r["at"][1]["at_jst"]).astimezone(UTC) == datetime.datetime(2027, 1, 3, 9, 0, tzinfo=UTC)
    assert "push notification (not e-mail)" in r["how"] and "do not know this one" in r["how"] and r["bring_numbers_back_to"] == "the original conversation" and "no repository change, no AWS" in r["how"]


def test_paper_records_the_run_day_schedule():
    for need in ("aws_run_schedule", "1 月 3 日", "17:00", "08:00 UTC", "予備の枠", "カレンダー"):
        assert need in PAPER
