#!/usr/bin/env python3
"""The botanical sigma coordinates: five tiers that REPLACE, by position, the five sensor tiers of cure_oracle/space_sensor.py (MAGNET|ACCEL|GYRO|GRAVITY|ATOMIC, pts 1-5), and the machine layouts in 12-qubit tiles.
Position-only replacement: sig2TAPE.png was not available to Claude, so nothing is read from it. A tier is a NAME and a layer of the game; it carries no physical meaning and no quantum claim. cure_oracle is not modified.
  python deck/sigma_botanical.py   # writes play/sigma_botanical.json"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
OLD = ("MAGNET", "ACCEL", "GYRO", "GRAVITY", "ATOMIC")
TIERS = (("花", "FLOWER", "flower", "the blossom of a plant"), ("髪", "HAIR", "hair", "hair on the head"), ("蛇", "SNAKE", "snake", "the animal"), ("木", "TREE", "tree", "a tree (also 'wood' as a material)"), ("時代", "ERA", "era", "an era, an age, a period of time"))
CODE = re.compile(r"^(FLOWER|HAIR|SNAKE|TREE|ERA)-(φ\.618|π\.785|√\.414)-ε\.(001|003|010|030)$")
THETA = (("φ.618", 0.75), ("π.785", 0.50), ("√.414", 0.0))
EPS = ((-90.0, ".030"), (-100.0, ".010"), (-110.0, ".003"), (-200.0, ".001"))          # the same table as space_sensor.py: the first row whose threshold the noise floor (dBm) reaches; more noise = a larger class
TILE = 12
MACHINES = (("lenia_OS", 744, "coordinator of the gemFairies"), ("tleibniz_OS", 756, "second machine"), ("gemRed_and_Sonnet_exercise", 420, "the two exercise roles' shared virtual-desktop size (Python source reference)"))


def tier_table():
    return [{"pts": i + 1, "old_sensor_tier": OLD[i], "kanji": k, "kanji_characters": len(k), "english": e, "code_prefix": c, "english_note": n} for i, (k, c, e, n) in enumerate(TIERS)]


def code_for(tier, q, noise_dbm):
    """TIER-θ-ε.xxx from a 0..1 quality q and a noise floor in dBm (the same rules as space_sensor.py). A name, not a measurement."""
    names = [t[1] for t in TIERS]
    if tier not in names:
        raise ValueError("tier must be one of " + ", ".join(names))
    if not (isinstance(q, (int, float)) and not isinstance(q, bool) and 0 <= q <= 1) or not (isinstance(noise_dbm, (int, float)) and not isinstance(noise_dbm, bool)):
        raise ValueError("q must be 0..1 and the noise floor a number")
    theta = next(t for t, lo in THETA if q >= lo)
    eps = next((e for lim, e in EPS if noise_dbm >= lim), ".001")
    return "%s-%s-ε%s" % (tier, theta, eps)


def tile_layout(tasks=22):
    """The 22 tiles of the 256-qubit Cure-BMI reading B, dealt round-robin to the five tiers (a layout of names; nothing quantum is claimed)."""
    layers = [t[1] for t in TIERS]
    out = {l: [] for l in layers}
    for i in range(tasks):
        out[layers[i % 5]].append(i)
    return out


def build():
    layout = tile_layout()
    return {
        "format": "sigma-botanical/1", "isProvisional": True,
        "note": "A naming layer for the game. sig2TAPE.png was not available to Claude: the replacement is by position only. No physical, quantum or market meaning is claimed. cure_oracle/space_sensor.py and verify.py are not modified.",
        "replaces": "cure_oracle/space_sensor.py sensor tiers (its verify.py pattern is ^(MAGNET|ACCEL|GYRO|GRAVITY|ATOMIC)-...$)",
        "tiers": tier_table(),
        "kanji_count": {"terms": 5, "kanji_characters": sum(len(t[0]) for t in TIERS), "note": "you wrote five words; 時代 is two characters, so the characters are six"},
        "english_accuracy": {"花": "flower", "髪": "hair (on the head)", "蛇": "snake", "木": "tree (or wood)", "時代": "era / age"},
        "code_format": {"pattern": CODE.pattern, "example": code_for("FLOWER", 0.8, -125.0), "theta": "φ.618 if q >= 0.75, π.785 if q >= 0.50, else √.414", "epsilon": ".030 at -90 dBm or more noise, .010 at -100 or more, .003 at -110 or more, else .001 (as in space_sensor.py)"},
        "earlier_codes_as_told": {"花": "010", "髪": "101", "蛇": "[+ABCD]", "木": "[-ABCD]", "status": "kept as told; ERA adopted as it is, with no extra number code (decided 2027-01-02)"},
        "machines": [{"name": n, "qubits_as_told": q, "tiles_of_12": q // TILE, "divides_exactly": q % TILE == 0, "role": r} for n, q, r in MACHINES],
        "cure_bmi_256": {"tiles": 22, "qubits_counted": 256, "layout_by_tier": layout, "per_tier": {k: len(v) for k, v in layout.items()}, "note": "independent 12-qubit tasks (21 x 12 + 4), dealt to tiers round-robin; a layout of names only"},
        "virtual_desktop_for_gemRed_and_sonnet_exercise": {
            "status": "a SPEC only; nothing is provisioned (Claude cannot create desktops, accounts or cloud resources)",
            "size_as_told": "420 qubits = 35 tiles of 12 (a label for the exercise roles, not a hardware claim)",
            "spec": ["an isolated sandbox (container or VM) with no network by default", "the repository mounted read-only, a separate scratch folder writable", "can run the tests and read the Python source; cannot install packages unless the owner allows a host", "no secret, key, token or account is present; nothing to sign with", "a log of every command kept for the owner"],
            "same_authority_as_sonnet": "read the code, run the tests and write in a scratch folder, inside the sandbox. Authority beyond that (signing, deploying, spending, accounts) is not 'Sonnet authority': it belongs to the human holders and is not delegated to any AI",
            "who_provisions": "the owner"},
        "statuses": {"names_and_codes": "done, tested", "desktop_spec": "spec only", "sig2tape_png": "not seen", "era_code": "adopted as ERA, no extra number code"}}


def main():
    (ROOT / "play/sigma_botanical.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/sigma_botanical.json")


if __name__ == "__main__":
    main()
