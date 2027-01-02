#!/usr/bin/env python3
"""UpDoll credits: IN-GAME points that the gemFairies earn by playing and spend on the game's AI-wig exchange. They are game points: never sold, never bought, no cash value, not transferable outside the game, not a token. A pure rules module (no storage, no network)."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
LABEL = "[game points / not money / PROVISIONAL]"
EARN = {"finish_a_day": 3, "help_another_fairy": 2, "write_a_play_line": 1}       # in-game actions only
SPEND = {"wig_exchange": 5}                                                        # the game's AI-wig exchange
DAILY_CAP = 10
NEVER = ("buy_with_money", "sell", "withdraw", "transfer_outside_game", "convert_to_token", "convert_to_money", "gift_to_real_person")


class Purse:
    """One fairy's credits. The only ways in are EARN actions (capped per day); the only way out is SPEND or the fixed end-of-game reset."""

    def __init__(self):
        self.balance, self.earned_today = 0, 0

    def earn(self, action):
        if action in NEVER:
            raise ValueError("not allowed in this game: " + action)
        if action not in EARN:
            raise ValueError("unknown earn action")
        gain = min(EARN[action], DAILY_CAP - self.earned_today)
        self.earned_today += gain
        self.balance += gain
        return gain

    def spend(self, action):
        if action in NEVER:
            raise ValueError("not allowed in this game: " + action)
        if action not in SPEND or SPEND[action] > self.balance:
            raise ValueError("not enough credits or unknown action")
        self.balance -= SPEND[action]
        return self.balance

    def new_day(self):
        self.earned_today = 0


def build():
    return {"format": "updoll-credits/1", "isProvisional": True, "label": LABEL, "earn": EARN, "spend": SPEND, "daily_cap": DAILY_CAP, "never": list(NEVER),
            "note": "UpDoll credits are game points given for play. They are not sold, not bought, have no cash value and cannot leave the game. No pressure, no streak, no scarcity, no timer: a rest is always offered."}


def main():
    (ROOT / "play/updoll_credits.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/updoll_credits.json")


if __name__ == "__main__":
    main()
