"""Generate one MQL5 source per language from NeoRack.mq5.template + i18n.json, with the inputs taken from neo.DEFAULTS.

    python kaggle/lego_circuit/mt5/make_mql.py

Writes NeoRack_<lang>.mq5 (UTF-8 with BOM). The parameter list can therefore never drift from the Python toy rack.
Add a language by adding a block to i18n.json (all keys required); native review of every translation is advised.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

here = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("neo", here.parent / "neo.py")
N = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(N)


def camel(name: str) -> str:
    return "Inp" + "".join(p.capitalize() for p in name.split("_"))


def inputs_block(lang: dict) -> str:
    lines = []
    for name, default in N.DEFAULTS.items():
        typ = "int" if isinstance(default, int) else "double"
        value = str(default) if typ == "int" else repr(float(default))
        lines.append(f"input {typ:<19}{camel(name)} = {value};".ljust(48) + f"// {lang['params'][name]}")
    return "\n".join(lines)


def load_i18n() -> dict:
    return json.loads((here / "i18n.json").read_text(encoding="utf-8"))


def required_keys() -> set[str]:
    return {"name", "title", "description", "score", "state", "strike", "rotate", "loaded", "rule", "bb_role", "alert", "params"}


def render(code: str, lang: dict) -> str:
    missing = required_keys() - set(lang) | (set(N.DEFAULTS) - set(lang.get("params", {})))
    if missing:
        raise KeyError(f"missing translation keys: {sorted(missing)}")
    text = (here / "NeoRack.mq5.template").read_text(encoding="utf-8")
    for key, token in (("name", "LANG_NAME"), ("title", "TITLE"), ("description", "DESCRIPTION"), ("score", "SCORE"), ("state", "STATE"),
                       ("strike", "STRIKE"), ("rotate", "ROTATE"), ("loaded", "LOADED"), ("rule", "RULE"), ("bb_role", "BB_ROLE"), ("alert", "ALERT")):
        text = text.replace("{{" + token + "}}", lang[key])
    return text.replace("{{INPUTS}}", inputs_block(lang))


def build_all() -> dict[str, str]:
    return {code: render(code, lang) for code, lang in load_i18n().items()}


if __name__ == "__main__":
    for code, text in build_all().items():
        (here / f"NeoRack_{code}.mq5").write_text(text, encoding="utf-8-sig")
        print("wrote", f"NeoRack_{code}.mq5")
