"""Checker for play/travel_log.json: the fictional 400-light-year travelogue (2 ly per click), calendars as a demo 'weather instrument'. Offline."""
import importlib.util
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("calendar_weather", NS / "calendar_weather.py")
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "残りわずか", "見逃", "急い")
REAL = ("ティツィアーノ", "クリムト", "ウォーホル", "バスキア", "華岡青洲", "ベッリーニ", "ヴェロネーゼ")


class LogError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or NS / "play/travel_log.json").read_text(encoding="utf-8"))


def check(t, stage=None):
    if t.get("format") != "travel-log/1" or t.get("isProvisional") is not True:
        raise LogError("not a provisional travel-log/1")
    for needle in ("FICTIONAL", "not a weather forecast", "not for use while driving", "never right or wrong", "tabular approximation", "not implemented", "No real person speaks"):
        if needle not in t["note"]:
            raise LogError("note must state: " + needle)
    sc = t["scale"]
    if (sc["total_ly"], sc["clicks"], sc["ly_per_click"]) != (400, 200, 2):
        raise LogError("400 light-years over 200 clicks at 2 per click")
    h = t["hud"]
    if h["not_for_driving"] is not True or h["label"] != "DEMO" or set(h["states"]) != {"on_course", "resting", "paused"} or not h["stop"]:
        raise LogError("the HUD is a labelled demo with pace states only and a stop")
    legs = t["legs"]
    if [l["id"] for l in legs] != ["leg%d" % i for i in range(1, 9)] or [l["chapter"] for l in legs] != ["ch%d" % i for i in range(1, 9)]:
        raise LogError("eight legs, one per chapter")
    for i, l in enumerate(legs):
        frm = i * 25 + 1
        if l["clicks"] != [frm, frm + 24] or l["ly"] != [2 * (frm - 1), 2 * (frm + 24)]:
            raise LogError("%s: clicks and light-years must follow 25 clicks and 50 ly per leg" % l["id"])
        if not 3 <= len(l["log"]) <= 5 or any(not 1 <= len(x) <= 60 or any(c in x for c in "<>@\n") for x in l["log"]):
            raise LogError("%s: 3-5 log lines of at most 60 plain characters" % l["id"])
        d = tuple(l["example_date"])
        if l["weather_line"] != cw.weather_line(cw.calendar_report(*d)):
            raise LogError("%s: the weather line must be the computed one" % l["id"])
        if "デモ" not in l["weather_line"] or "天気予報ではありません" not in l["weather_line"]:
            raise LogError("%s: the weather line is labelled as a demo" % l["id"])
        inst = l["instrument"]
        if inst not in t["instruments"]:
            raise LogError("%s: unknown instrument" % l["id"])
        if (not t["instruments"][inst]) != bool(l["unimplemented"]):
            raise LogError("%s: an unimplemented calendar must be flagged" % l["id"])
        if l["status"] == "outline" and "(予定)" not in l["port"]:
            raise LogError("%s: an outlined leg's port is marked 予定" % l["id"])
        if stage is not None and any(c not in stage["claims"] for c in l["claims"]):
            raise LogError("%s: cites a claim the stage does not list" % l["id"])
    blob = json.dumps(legs, ensure_ascii=False)
    for w in PRESSURE:
        if w in blob:
            raise LogError("pressure wording: " + w)
    for w in REAL:
        if w in blob:
            raise LogError("a real person's name: " + w)
    if "400光年" not in legs[-1]["log"][-1]:
        raise LogError("the log ends at 400 light-years")
    return True
