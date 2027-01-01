"""Checker for play/venice_scenes.json: fictional stand-in speakers for two historical disputes transposed to Venice, with ledger-linked captions and a layer decision. Offline."""
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
REAL = ("ティツィアーノ", "クリムト", "ウォーホル", "バスキア", "ヴェサリウス", "シルウィウス", "ヴェロネーゼ", "ヴィトゲンシュタイン", "クラーナハ", "ルター", "Titian", "Klimt", "Warhol", "Basquiat", "Vesalius", "Sylvius", "Veronese", "Wittgenstein")
FILM = ("ポケモン", "サトシ", "ピカチュウ", "ラティ", "pokemon", "pikachu", "latias", "latios")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "残りわずか", "見逃", "急い")


class VeniceError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or NS / "play/venice_scenes.json").read_text(encoding="utf-8"))


def check(v, stage=None):
    if v.get("format") != "venice-scenes/1" or v.get("isProvisional") is not True:
        raise VeniceError("not a provisional venice-scenes/1")
    for needle in ("FICTIONAL", "No real person speaks", "not history", "motives or psychology"):
        if needle not in v["note"]:
            raise VeniceError("note must state: " + needle)
    for pid, p in v["personas"].items():
        if p["fictional"] is not True:
            raise VeniceError("persona must be fictional")
        spoken = pid + p["name"] + p["role"]
        if any(r.lower() in spoken.lower() for r in REAL):
            raise VeniceError("a real person's name cannot be a persona: " + pid)
        if not p["analog_note"].strip():
            raise VeniceError("each persona states what function it stands for")
    for s in v["scenes"]:
        if not 4 <= len(s["lines"]) <= 10:
            raise VeniceError("scene length")
        first = s["lines"][0]
        if first["who"] != "luna6" or "報告あり・未確認" not in first["text"]:
            raise VeniceError("a scene opens with the narrator's 'reported, unverified' caption")
        for l in s["lines"]:
            if l["who"] not in v["personas"] or not (1 <= len(l["text"]) <= 70) or any(c in l["text"] for c in "<>@\n"):
                raise VeniceError("bad line in " + s["id"])
            if l["who"] != "luna6" and any(r in l["text"] for r in REAL):
                raise VeniceError("a persona's line names a real person")
        if stage is not None and any(c not in stage["claims"] for c in s["claims"]):
            raise VeniceError("scene cites a claim the stage does not list")
        if s["lines"][-1]["who"] != "luna6":
            raise VeniceError("a scene ends with the narrator")
    blob = json.dumps(v["scenes"], ensure_ascii=False)
    for w in FILM + PRESSURE:
        if w in blob:
            raise VeniceError("banned wording: " + w)
    L = v["layers"]
    if [L[k]["order"] for k in L] != [1, 2, 3]:
        raise VeniceError("layers are ordered 1, 2, 3")
    d = v["decision"]
    if d["first"] not in L or set(d["then"]) != set(L) - {d["first"]} or "proposal" not in d["status"]:
        raise VeniceError("the decision names a first layer, the others after, and stays a proposal")
    if "died in 1918" not in v["layer_note"] or "not supported" not in v["layer_note"]:
        raise VeniceError("the layer note must carry the corrections")
    return True
