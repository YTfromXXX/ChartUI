"""Mail exchange plan for gemBlue / gemRed and the 15-second aim-practice scene. Drafts only: nothing is sent, no address is stored. Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
ADDRESS = re.compile(r"\S+@\S+")
SLOT = re.compile(r"^\{[A-Z0-9_]+\}$")
PRESSURE = ("今すぐ", "至急", "早く返", "なぜ返信", "返事がない", "無視", "最後の警告", "限定", "後悔", "見逃", "急い")
VIOLENT = ("殺", "撃ち", "銃", "血", "倒す", "敵", "戦場", "爆", "死")
HUMANS = ("人型", "兵士", "人間", "人影")
CAP_MAX = 3


class MailPlanError(ValueError):
    pass


def load(rel):
    return json.loads((NS / rel).read_text(encoding="utf-8"))


def footer(n, cap=3):
    """The reminder count goes at the END of every mail. n = reminders already sent for this unanswered thread."""
    if not (isinstance(n, int) and 0 <= n <= cap <= CAP_MAX):
        raise MailPlanError("reminder count must be 0..cap and cap at most %d" % CAP_MAX)
    state = "これ以上は送りません" if n == cap else "返信が来たら 0 に戻ります"
    return "--\n催促: %d回 (上限%d回、%s)\n配信の停止は「停止」と返信してください。" % (n, cap, state)


def next_reminder(n, replied, cap=3):
    """Reply resets to 0; otherwise +1 until the cap, then None (stop and wait)."""
    if replied:
        return 0
    return n + 1 if n < cap else None


def _texts(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from _texts(v)


def check_mail(m):
    if m.get("format") != "mail-exchange/1" or m.get("isProvisional") is not True:
        raise MailPlanError("not a provisional mail-exchange/1")
    for needle in ("DRAFTS only", "nothing is sent", "no address is stored", "mail carries no commands", "the owner sends by hand"):
        if needle not in m["note"]:
            raise MailPlanError("note must state: " + needle)
    if ADDRESS.search(json.dumps(m, ensure_ascii=False)):
        raise MailPlanError("an address is never stored")
    r = m["routes"]
    if set(r) != {"gemBlue", "gemRed"} or not all(SLOT.match(x) for v in r.values() for x in v["slots"]) or len(r["gemBlue"]["slots"]) != 2 or len(r["gemRed"]["slots"]) != 1:
        raise MailPlanError("routes use empty slots only")
    rem = m["reminders"]
    if not (1 <= rem["cap"] <= CAP_MAX) or rem["reset_on_reply"] is not True or rem["count_goes_at_end"] is not True or rem["only_to_owner_addresses"] is not True or rem["blame_words"] is not False:
        raise MailPlanError("reminders are capped, reset on reply, counted at the end and only to the owner's own addresses")
    if m["cadence"]["sender"] != "owner by hand" or m["cadence"]["automatic_sending"] is not False:
        raise MailPlanError("the owner sends by hand")
    if not m["stop_word"] or not any(x.startswith("turns: alternate") for x in m["format_rules"]):
        raise MailPlanError("stop word and alternating turns")
    mails = m["rounds"]
    if not mails:
        raise MailPlanError("at least one round")
    last_from = None
    for rd in mails:
        for d in rd["mails"]:
            if d["from"] not in ("gemBlue", "gemRed") or d["from"] == last_from:
                raise MailPlanError("turns alternate between gemBlue and gemRed")
            last_from = d["from"]
            body = d["body"]
            if not body.endswith(footer(d["reminder_n"], rem["cap"])):
                raise MailPlanError("every mail ends with its reminder count")
            for w in PRESSURE:
                if w in body:
                    raise MailPlanError("pressure wording: " + w)
            if len(d["subject"]) > 60 or len(body) > 900:
                raise MailPlanError("short subject and body")
            if d["from"] == "gemBlue" and d["topic"] == "weather" and not d["subject"].startswith("Re:") and "気象庁" not in body and "{WEATHER_SOURCE}" not in body:
                raise MailPlanError("a weather mail names its source slot and invents no forecast")
    if not m["research_tasks"] or any(t["status"] != "未実施" for t in m["research_tasks"]):
        raise MailPlanError("research tasks are listed as not yet done")
    return True


def check_aim(a):
    if a.get("format") != "aim-scene/1" or a.get("isProvisional") is not True:
        raise MailPlanError("not a provisional aim-scene/1")
    for needle in ("target practice", "no people", "no weapons", "no violence", "15 seconds", "not affiliated"):
        if needle not in a["note"]:
            raise MailPlanError("note must state: " + needle)
    if a["duration_seconds"] != 15 or a["rest_button"] is not True or a["collects_personal_data"] is not False or a["streaks"] is not False or a["leaderboard"] is not False or a["timer_pressure_text"] is not False:
        raise MailPlanError("fifteen seconds, rest button, no data, no streaks, no leaderboard")
    if a["targets"]["shape"] != "circle" or a["targets"]["count"] > 9:
        raise MailPlanError("abstract circle targets")
    tl = a["timeline"]
    if tl[0]["t"] != 0 or tl[-1]["t"] != 15 or [x["t"] for x in tl] != sorted(x["t"] for x in tl):
        raise MailPlanError("timeline runs 0 to 15 in order")
    blob = "\n".join(_texts({k: v for k, v in a.items() if k not in ("note", "guards")}))
    for w in VIOLENT + HUMANS + PRESSURE:
        if w in blob:
            raise MailPlanError("banned wording: " + w)
    if not any("休" in x["text"] for x in tl):
        raise MailPlanError("the end offers a rest")
    return True
