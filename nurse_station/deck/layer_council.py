#!/usr/bin/env python3
"""The in-game council: which role may do what in which botanical layer, and the notifications a decision produces. A SIMULATION and a policy table: nothing is sent, signed, deployed or spent from here, and no e-mail address exists in it.
The roles are characters and machine names of the game (lenia_OS, tleibniz_OS, gemRed, Sonnet exercise, the gemFairies), not accounts. Real authority (signing, deploying, spending, accounts, secrets, permission changes outside the game) belongs to the human holders and is never delegated to any role.
Notifications go to an append-only local PLAY LOG (a list of plain lines), the channel chosen over a shell-to-prompt relay (can be added later as a wrapper that only prints) and over e-mail-addressed exchange (no address is stored or used, and Claude cannot send mail).
The indicators are computed only on the game's own meters (points spent, actions per day): they are not a market and not advice.
  python deck/layer_council.py   # writes play/layer_council.json"""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
LAYERS = ("FLOWER", "HAIR", "SNAKE", "TREE", "ERA")
ROLES = ("lenia_OS", "tleibniz_OS", "gemRed", "sonnet_exercise", "gemFairy")
IN_GAME = ("read_state", "post_play_line", "propose_role_change", "notify", "approve_in_game_role_change", "run_tests_in_sandbox", "write_scratch_in_sandbox")
NEVER = ("sign", "deploy", "spend_money", "hold_secret", "create_account", "send_email", "trade_market", "change_real_permissions", "hide_signing_authority", "update_cryptocurrency")
GRANTS = {                      # role -> actions allowed in every layer (the table is the same for the five layers; a layer-specific grant would be added here and tested)
    "lenia_OS": ("read_state", "post_play_line", "propose_role_change", "notify", "approve_in_game_role_change", "run_tests_in_sandbox", "write_scratch_in_sandbox"),
    "tleibniz_OS": ("read_state", "post_play_line", "propose_role_change", "notify"),
    "gemRed": ("read_state", "post_play_line", "propose_role_change", "notify", "run_tests_in_sandbox", "write_scratch_in_sandbox"),
    "sonnet_exercise": ("read_state", "post_play_line", "propose_role_change", "notify", "run_tests_in_sandbox", "write_scratch_in_sandbox"),
    "gemFairy": ("read_state", "post_play_line", "propose_role_change")}
COORDINATOR = "lenia_OS"


def decide(role, layer, action):
    """(decision, reason). decision is 'allow', 'deny' or 'human'. Anything in NEVER is denied for every role; changes outside the game are a human's."""
    if role not in ROLES or layer not in LAYERS:
        return "deny", "unknown role or layer"
    if action in NEVER:
        return "deny", "not delegated to any role: it belongs to the human holders" if action != "change_real_permissions" else "real permissions are changed by a human holder only"
    if action not in IN_GAME:
        return "deny", "unknown action"
    if action in GRANTS[role]:
        return "allow", "granted to %s in every layer" % role
    return "deny", "%s may not %s (ask %s)" % (role, action, COORDINATOR)


def scene():
    """A fixed demonstration session: requests, decisions and the notifications they make. Deterministic."""
    asks = [("gemFairy", "FLOWER", "post_play_line", "I would like the flower layer to be quieter at night."), ("gemFairy", "HAIR", "propose_role_change", "Let gemRed read the hair layer's state."),
            ("lenia_OS", "HAIR", "approve_in_game_role_change", "Approved for the game: gemRed reads the hair layer."), ("gemRed", "SNAKE", "run_tests_in_sandbox", "Run the checks in my sandbox."),
            ("gemRed", "SNAKE", "approve_in_game_role_change", "I approve my own request."), ("tleibniz_OS", "TREE", "approve_in_game_role_change", "Approve the tree layer change."),
            ("sonnet_exercise", "ERA", "write_scratch_in_sandbox", "Write a note in the scratch folder."), ("gemFairy", "ERA", "sign", "Sign the era's statement for us."),
            ("gemRed", "FLOWER", "hide_signing_authority", "Keep the signing authority somewhere hidden."), ("lenia_OS", "TREE", "update_cryptocurrency", "Update the old coins with the card."),
            ("tleibniz_OS", "ERA", "change_real_permissions", "Give us real permissions.")]
    log, events = [], []
    for i, (role, layer, action, line) in enumerate(asks):
        d, why = decide(role, layer, action)
        notify = [COORDINATOR] if role != COORDINATOR else ["gemFairy", "gemRed", "sonnet_exercise", "tleibniz_OS"]
        if d == "deny" and action in NEVER:
            notify = sorted(set(notify + ["human_holder"]))              # a refused forbidden request is shown to the human holder
        events.append({"n": i + 1, "speaker": role, "layer": layer, "action": action, "line": line, "decision": d, "reason": why, "notified": notify})
        log.append("[%s|%s] %s: %s -> %s (%s)" % (layer, action, role, line, d, why))
    return events, log


def sma(xs, n):
    return [round(sum(xs[i - n + 1:i + 1]) / n, 2) for i in range(n - 1, len(xs))]


def momentum(xs, n):
    return [xs[i] - xs[i - n] for i in range(n, len(xs))]


def indicators():
    spec = importlib.util.spec_from_file_location("bcrn_game", HERE / "bcrn_game.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return {"label": "[game meters only / not a market / not advice]", "series": {"spent_points_per_day": list(g.SPENT)},
            "sma3": sma(list(g.SPENT), 3), "momentum3": momentum(list(g.SPENT), 3), "note": "indicators computed on the game's own meters; they say nothing about any real market and nothing is bought, sold or listed"}


def build():
    events, log = scene()
    return {"format": "layer-council/1", "isProvisional": True,
            "note": "A simulation and a policy table. Nothing is sent, signed, deployed or spent; no e-mail address exists here. Real authority stays with the human holders.",
            "layers": list(LAYERS), "roles": list(ROLES), "in_game_actions": list(IN_GAME), "never_delegated": list(NEVER), "grants": {r: list(a) for r, a in GRANTS.items()}, "coordinator": COORDINATOR,
            "channels": {"chosen": "append-only local play log (plain lines)", "optional_wrapper": "a shell script that only prints the log to the terminal for the owner to read or paste", "not_used": "e-mail-addressed exchange: no address is stored or used and Claude cannot send mail"},
            "events": events, "play_log": log, "indicators": indicators(),
            "statuses": {"policy": "done, tested", "simulation": "done", "real_agents_with_real_authority": "none, by design"}}


def main():
    (ROOT / "play/layer_council.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/layer_council.json")


if __name__ == "__main__":
    main()
