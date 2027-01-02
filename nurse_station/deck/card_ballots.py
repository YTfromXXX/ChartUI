"""Checker for play/card_ballots.json: one three-item ballot for each of the two pasted memory cards (S1 for gemRed's shop, C1 for gemPurple's shop). The owner's card pictures are never stored. Offline."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent


class BallotError(ValueError):
    pass


def load(rel="play/card_ballots.json"):
    return json.loads((HERE / rel).read_text(encoding="utf-8"))


def check(b, exam, polls, personas, menu):
    for needle in ("FICTIONAL", "three items", "never stored", "no real person", "no payment"):
        if needle not in b["note"]:
            raise BallotError("note must state: " + needle)
    bl = b["ballots"]
    if [x["card"] for x in bl] != ["S1", "C1"] or [x["shop"] for x in bl] != ["red", "purple"] or [x["menu_card"] for x in bl] != ["r1", "p1"]:
        raise BallotError("S1 for red's shop and C1 for purple's shop, on the first card of each shelf")
    ids = {c["id"]: c for c in menu["cards"]}
    for x in bl:
        if x["menu_card"] not in ids or ids[x["menu_card"]]["shop"] != x["shop"] or x["card_picture_stored"] is not False or len(x["items"]) != 3 or x["status"] != "design":
            raise BallotError("%s: a menu card of its own shop, a picture never stored, three items" % x["card"])
    s1, c1 = bl
    if [i["ref"] for i in s1["items"]] != ["q1", "q2", "q3"] or s1["source"] != "play/wig_exam.json" or [i["points"] for i in s1["items"]] != [exam["points"]["q1"], exam["points"]["q2"], exam["points"]["q3"]]:
        raise BallotError("S1's three items are the three questions of the stylist test with their points")
    if [i["ref"] for i in c1["items"]] != ["games", "music", "instrument"] or c1["source"] != "play/purple_polls.json" or [i["ref"] for i in c1["items"]] != [p["id"] for p in polls["polls"]]:
        raise BallotError("C1's three items are the three polls")
    if c1["items"][2]["persona_source"] != "play/music_personas.json" or len(personas["personas"]) != len(c1["items"][2]["options"]) or c1["items"][2]["options"] != [p["instrument"] for p in personas["personas"]]:
        raise BallotError("C1's instrument item leads to the persona and costume design")
    if s1["participants"]["invented"] is not True or s1["participants"]["real_persons"] is not False or s1["participants"]["upload"] is not False or c1["adult_only"] is not True or c1["stored"] is not False:
        raise BallotError("invented participants, no upload, adults only, nothing stored")
    blob = json.dumps({k: v for k, v in b.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "催促", "お会計", "IBM", "POP PASS", "@", "叔母", "親が"):
        if w in blob:
            raise BallotError("banned wording: " + w)
    return True
