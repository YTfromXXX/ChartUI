"""Checker for play/cyber_venice_world.json: a game-like cyber-Venice world bible with owner's associations drawn as shapes, a Gilgamesh-shaped frame, and guards."""
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
SNOW_CRASH_NAMES = ("ヒロ・プロタゴニスト", "Hiro Protagonist", "Y.T.", "レイヴン", "Raven", "Juanita", "ファン・チャン", "Uncle Enzo")
ADVICE = ("予言します", "あなたの運命", "治ります", "占い結果", "祈れば", "効果があります")
SHAPES = ("table", "suspended_line", "spiral", "branching", "cycle60")


class WorldError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or NS / "play/cyber_venice_world.json").read_text(encoding="utf-8"))


def check(w, stage=None):
    if w.get("format") != "world-bible/1" or w.get("isProvisional") is not True:
        raise WorldError("not a provisional world-bible/1")
    for needle in ("INSPIRATIONS", "no text, character or plot line of Snow Crash", "predicts, heals or advises", "OWNER'S ASSOCIATIONS", "no shared historical or theological origin"):
        if needle not in w["note"]:
            raise WorldError("note must state: " + needle)
    ids = [c["id"] for c in w["correspondences"]]
    if ids != ["supper_table", "hanged_man", "jonah", "descent_tree", "eto"]:
        raise WorldError("five correspondences in order")
    for c in w["correspondences"]:
        if c["shape"] not in SHAPES or not c["note"]:
            raise WorldError("a correspondence is a shape with a note")
        if stage is not None and any(x not in stage["claims"] for x in c["claims"]):
            raise WorldError("a correspondence cites a claim the stage does not list")
    if "biology, not theology" not in [c for c in w["correspondences"] if c["id"] == "descent_tree"][0]["note"]:
        raise WorldError("Darwin is borrowed as a shape only")
    if "never as a prediction" not in [c for c in w["correspondences"] if c["id"] == "hanged_man"][0]["note"]:
        raise WorldError("tarot is an image, never a prediction")
    if "no scripture is quoted" not in [c for c in w["correspondences"] if c["id"] == "jonah"][0]["note"]:
        raise WorldError("no scripture is quoted")
    beats = w["gilgamesh_frame"]["beats"]
    if [b["id"] for b in beats] != ["loss", "journey", "failed_gift", "wall"] or [b["deck"] for b in beats] != ["ch1-ch2", "ch3-ch5", "ch6-ch7", "ch8"]:
        raise WorldError("Gilgamesh frame: four beats over chapters 1-8")
    g = w["game_feel"]
    if g["no_score"] is not True or g["no_pressure"] is not True or "25" not in g["rest_camp"] or not g["stop"]:
        raise WorldError("no score, no pressure, a rest every 25 clicks, a stop")
    c = w["cast"]["takuroku"]
    if c["fictional"] is not True or "opt in" not in c["analog_note"] or "leave at any time" not in c["analog_note"]:
        raise WorldError("the home-recording player is fictional and tests only with opt-in listeners")
    if len(w["guards"]) < 6:
        raise WorldError("guards required")
    blob = json.dumps(w, ensure_ascii=False)
    for n in SNOW_CRASH_NAMES:
        if n in blob:
            raise WorldError("a Snow Crash character name: " + n)
    for a in ADVICE:
        if a in blob:
            raise WorldError("advice or prediction wording: " + a)
    return True
