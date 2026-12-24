"""Slot `venetian_solitaire`: only the confirmed basic rules (rules.json). No game engine; nothing here is inferred."""
import json
import pathlib

RULES = json.load(open(pathlib.Path(__file__).with_name("rules.json")))
