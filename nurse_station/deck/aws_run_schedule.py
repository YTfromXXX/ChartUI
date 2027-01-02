#!/usr/bin/env python3
"""The schedule for the AWS shot day: 3 January 2027 (Japan time, JST = UTC+9, no daylight saving), from 17:00 JST until the deadline at 24:00 JST.
The owner runs everything; Claude cannot connect to AWS and runs nothing. This file only computes times: a time-boxed plan, a calendar file (with reminders, no attendee and no address) and a Markdown table. Queue times and device availability cannot be promised.
  python deck/aws_run_schedule.py   # writes play/aws_run_schedule.json, play/aws_run_schedule.ics and docs/aws_run_day.md"""
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
JST = datetime.timezone(datetime.timedelta(hours=9))
UTC = datetime.timezone.utc
DAY = datetime.date(2027, 1, 3)
DEADLINE = datetime.datetime(2027, 1, 4, 0, 0, tzinfo=JST)                   # "by midnight tomorrow night" as told on 2 January
START = datetime.datetime(2027, 1, 3, 17, 0, tzinfo=JST)                     # "from 17:00 today"


def at(h, m=0):
    return datetime.datetime(DAY.year, DAY.month, DAY.day, h, m, tzinfo=JST)


# (id, start, minutes, title, what, kind)
BLOCKS = [
    ("prep", at(15, 30), 60, "準備(まだなら)", "AWS アカウントとルートの多要素認証。予算の警告(例 3,000 円)。Braket の装置ごとの支出の上限。pip install amazon-braket-sdk、aws sso login。", "prepare"),
    ("check", at(16, 30), 30, "最終確認", "Braket の画面で、IQM Emerald の ARN、今の料金、地域、利用できる時間帯を確認。mkdir -p ~/bcrn_out。シミュレーターで 1 回(--tag sim)。", "prepare"),
    ("run1", at(17, 0), 15, "実機 1 回目(花)", "--card 1 --tag flower。見積もりが --max-usd 1 を超えるなら、何も送らずに止まる。", "run"),
    ("run2", at(17, 15), 15, "実機 2 回目(蛇)", "--card 1 --tag snake。1 回目の結果は上書きされない(同じ名前は断られる)。", "run"),
    ("sign", at(17, 30), 30, "結果の確認と署名", "counts の合計が 100、duration_seconds を見る。署名するのは、あなた(Claude は署名しない)。", "finish"),
    ("report", at(18, 0), 30, "結果を私に見せる", "counts と所要時間(数字)と、署名の文書の名前だけを見せてください。鍵と口座の情報は、見せない。記録は、私が行う。", "finish"),
    ("fallback1", at(19, 0), 30, "予備の枠 1", "17 時に装置が使えなかった、または待ちが長かった場合の、やり直し。", "fallback"),
    ("fallback2", at(21, 0), 30, "予備の枠 2", "同上。", "fallback"),
    ("fallback3", at(23, 0), 30, "予備の枠 3(最後)", "同上。ここまでに送らなければ、今日は終わりにする。", "fallback"),
    ("stop", at(23, 30), 30, "今日の終了(余裕 30 分)", "24:00 が期限。送っていない依頼があれば、日をあらためる。急がない。", "stop"),
]


def fmt(dt):
    return dt.strftime("%H:%M")


def build():
    rows = []
    for bid, st, mins, title, what, kind in BLOCKS:
        en = st + datetime.timedelta(minutes=mins)
        rows.append({"id": bid, "kind": kind, "title": title, "what": what, "start_jst": st.isoformat(), "end_jst": en.isoformat(), "start_utc": st.astimezone(UTC).isoformat(), "end_utc": en.astimezone(UTC).isoformat(), "minutes": mins})
    return {"format": "aws-run-schedule/1", "isProvisional": True,
            "note": "Times only. The owner runs everything: Claude cannot connect to AWS and runs nothing. Queue waits and a device's availability cannot be promised (check the Braket console). No payment reminder, no pressure: stopping is always allowed.",
            "timezone": "Asia/Tokyo (JST = UTC+9, no daylight saving)", "day": DAY.isoformat(), "weekday": "Sunday", "from_as_told": "17:00 today", "deadline_as_told": "by midnight tomorrow night (told on 2 January)",
            "deadline_jst": DEADLINE.isoformat(), "deadline_utc": DEADLINE.astimezone(UTC).isoformat(), "first_shot_jst": START.isoformat(), "first_shot_utc": START.astimezone(UTC).isoformat(),
            "blocks": rows, "buffer_before_deadline_minutes": int((DEADLINE - (datetime.datetime.fromisoformat(rows[-1]["start_jst"]))).total_seconds() // 60),
            "cost": {"two_tasks_usd": 0.92, "two_tasks_yen_at_159_2": 146, "per_task_usd": 0.46, "max_usd_per_task": 1, "source": "docs/aws_next_steps.md; reported rates, unverified"},
            "commands_in": "docs/aws_next_steps.md", "reminders_to_owner": {"how": "two one-shot scheduled tasks that each start a NEW conversation and send a push notification (not e-mail); the notification only shows on devices that allow notifications from the Claude app; those conversations do not know this one and do nothing else (no repository change, no AWS)", "bring_numbers_back_to": "the original conversation", "at": [{"at_jst": at(16, 30).isoformat(), "why": "before the first shot: check the preparation"}, {"at_jst": at(18, 0).isoformat(), "why": "after the shots: bring the counts and the times back"}], "also": "the calendar file has a 10-minute alarm on every block"},
            "not_promised": ["a device being available at 17:00", "a queue time", "a shot duration of 0.03 s (it cannot be set)", "prices (reported, unverified)"]}


def fold(line):
    """RFC 5545 line folding at 75 octets (counting UTF-8 bytes), continuation lines start with one space."""
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        limit = 75 if not out else 74
        if len(cur) + len(b) > limit:
            out.append(cur)
            cur = b""
        cur += b
    out.append(cur)
    return "\r\n ".join(x.decode("utf-8") for x in out)


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics(data):
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SonnetBrowser//aws-run-schedule//JA", "CALSCALE:GREGORIAN"]
    for b in data["blocks"]:
        st = datetime.datetime.fromisoformat(b["start_utc"]).strftime("%Y%m%dT%H%M%SZ")
        en = datetime.datetime.fromisoformat(b["end_utc"]).strftime("%Y%m%dT%H%M%SZ")
        L += ["BEGIN:VEVENT", "UID:sonnetbrowser-aws-run-20270103-%s" % b["id"], "DTSTAMP:20270102T153200Z", "DTSTART:" + st, "DTEND:" + en, "SUMMARY:" + esc("AWS: " + b["title"]), "DESCRIPTION:" + esc(b["what"]),
              "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + esc(b["title"]), "TRIGGER:-PT10M", "END:VALARM", "END:VEVENT"]
    L.append("END:VCALENDAR")
    return "\r\n".join(fold(x) for x in L) + "\r\n"


def markdown(data):
    out = ["# AWS ショットの日の時間割(2027 年 1 月 3 日・日曜、日本時間)", "",
           "あなたが実行します(私は AWS に接続できず、何も実行しません)。時刻は日本時間(JST = UTC+9)で、UTC を添えました。**装置が使えること、待ち時間は、約束できません**(Braket の画面で確認)。期限は、**今夜 24:00**。", "",
           "| 日本時間 | UTC | 内容 | すること |", "|---|---|---|---|"]
    for b in data["blocks"]:
        s, e = datetime.datetime.fromisoformat(b["start_jst"]), datetime.datetime.fromisoformat(b["end_jst"])
        su = datetime.datetime.fromisoformat(b["start_utc"])
        out.append("| %s〜%s | %s | %s | %s |" % (fmt(s), fmt(e), su.strftime("%H:%M"), b["title"], b["what"]))
    out += ["", "- 費用の目安:2 依頼で約 0.92 ドル(約 146 円、1 ドル 159.2 円の場合)。1 依頼は約 0.46 ドル。`--max-usd 1` で、超えるなら止まる。", "- コマンドは `docs/aws_next_steps.md`。", "- 17:00 に装置が使えなければ、予備の枠(19:00・21:00・23:00)。**ここまでに送らなければ、今日は終わりにして、日をあらためる。**", "- あなたへの合図(スマートフォンへの通知)を、**16:30 と 18:00 に予約しました**(メールではありません。通知は、Claude アプリで通知を許可している端末にだけ届きます)。合図の会話は、この会話の内容を知らないので、**数字は、元の会話に持ってきてください**。カレンダーの予定にも、10 分前の通知がついています。", "- 急がない。迷ったら、止めてよい。", ""]
    return "\n".join(out)


def main():
    d = build()
    (ROOT / "play/aws_run_schedule.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "play/aws_run_schedule.ics").write_bytes(ics(d).encode("utf-8"))
    (ROOT / "docs/aws_run_day.md").write_text(markdown(d), encoding="utf-8")
    print("wrote play/aws_run_schedule.json, play/aws_run_schedule.ics and docs/aws_run_day.md")


if __name__ == "__main__":
    sys.exit(main())
