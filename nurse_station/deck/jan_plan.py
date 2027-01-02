#!/usr/bin/env python3
"""January plan: arithmetic and checklists only. Claude has no AWS, Apple or Google access and has run nothing there. Everything is provisional and not advice.
 (1) Cure-BMI 256-qubit test on IonQ Forte, from 15 January, about 20 minutes (14 + 2 + 4), 100 shots; (2) lenia_OS on IQM Emerald by 4 January with the search words 花 and 蛇;
 (3) tleibniz_OS (756) with the search words 大人(カードゲーム) and 子供(ボードゲーム); (4) the AWS account the owner must open first; (5) the iOS / Swift distribution path.
Rates are the reported ones of play/aws_plan.json (unopened summaries); the yen rate is an assumption. No key, account number or address belongs in any file.
  python deck/jan_plan.py   # writes play/jan_plan.json"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
YEN = 150.0
BUDGET_YEN = 30000


def usd(tasks, shots_total, per_task, per_shot):
    """tasks x per-task fee + shots_total x per-shot fee (the per-shot fee is charged on every shot of every task)."""
    return round(tasks * per_task + shots_total * per_shot, 4)


def split(total, parts):
    """total shots split over parts tasks as evenly as possible (the first tasks take the remainder)."""
    q, r = divmod(total, parts)
    return [q + 1] * r + [q] * (parts - r)


def build():
    plan = json.loads((ROOT / "play/aws_plan.json").read_text(encoding="utf-8"))["rates_reported_usd"]
    pt, ps = plan["per_task_usd"], plan["per_shot_usd_reported"]
    tiles = math.ceil(256 / 12)
    forte_a = usd(tiles, tiles * 100, pt, ps["IonQ Forte"])
    forte_b = usd(tiles, 100, pt, ps["IonQ Forte"])
    emerald = usd(2, 200, pt, ps["IQM Emerald (54 qubits)"])
    sh = split(100, tiles)
    y = lambda u: round(u * YEN)
    return {
        "format": "jan-plan/1", "isProvisional": True,
        "note": "Arithmetic and checklists only. Claude has no AWS, Apple or Google access and has run nothing there. Rates are reported (unopened summaries); the yen rate is an assumption. Not advice.",
        "roadmap_image_read_in_words": "the chart you sent lists six hardware milestones, from 54 physical qubits (2019) to 10^6, with a logical-qubit error rate for each. It is a third-party picture and is not stored. It is a reminder that a 256-qubit test made of 12-qubit tiles measures 12-qubit tasks, not one connected 256-qubit circuit and not logical qubits.",
        "owner_plan_p3_p4": {"P3": "gemFairy達に聞く", "P4": "SonnetBrowserをIOS市場にて使えるSwift環境を実装すること", "applied": "the deck and spec plan now use these two lines as written (GraphQL was folded into P1 as done)"},
        "test_256": {
            "when": "from 15 January, the date is the owner's (the device's availability window is not verified: check it in the console before that day)",
            "device": "IonQ Forte", "qubits": 256, "tiles_of_12": tiles, "tile_note": "256 = 21 x 12 + 4: the last tile uses 4 of its 12 qubits; independent tasks, not one connected circuit",
            "minutes_as_told": {"total": 20, "parts": [14, 2, 4]},
            "my_reading_of_the_parts": {"14": "submit the %d tile tasks and wait for the results (the queue is not controllable)" % tiles, "2": "collect the counts, compute each task's elapsed time and the SHA-256 of the result file", "4": "the holder signs the result file and verifies it"},
            "time_caveat": "on-demand Braket tasks wait in a queue: the 14 minutes cannot be guaranteed and a shot duration cannot be set (R6). A reserved window is billed by the hour and is reported to cost far more (not verified).",
            "shots_reading": {"A_100_per_task": {"tasks": tiles, "shots_per_task": 100, "usd": forte_a, "yen_at_assumed_rate": y(forte_a), "break_even_yen_per_usd": round(BUDGET_YEN / forte_a, 1), "within_30000_yen": y(forte_a) <= BUDGET_YEN},
                              "B_100_shots_split_over_the_tiles": {"tasks": tiles, "shots_per_task": sh, "shots_total": sum(sh), "usd": forte_b, "yen_at_assumed_rate": y(forte_b), "within_30000_yen": y(forte_b) <= BUDGET_YEN},
                              "recommended": "B (the cheaper reading of 100-way split shots); A is the ceiling and is within 30,000 yen only while the rate stays below the break-even rate",
                              "earlier_two_task_figure": {"tasks": 2, "shots_per_task": 100, "usd": usd(2, 200, pt, ps["IonQ Forte"]), "note": "the 16.6 USD figure was for two tasks, not for 256 qubits"}},
            "guards": ["a spending limit on the device in the console first (R2)", "--max-usd just above the estimate of the chosen reading", "the local simulator first (R1)", "the holder signs; Claude does not (R5)"]},
        "lenia_os_by_4_january": {
            "machine": "lenia_OS", "qubits_as_told": 744, "card": 1, "device": "IQM Emerald", "tasks": 2, "shots_per_task": 100,
            "usd": emerald, "yen_at_assumed_rate": y(emerald), "one_task_usd": usd(1, 100, pt, ps["IQM Emerald (54 qubits)"]),
            "search_words": [{"word": "花", "task": 1, "role": "the flower route"}, {"word": "蛇", "task": 2, "role": "the snake route"}],
            "spin": "the owner's chosen viewpoint angle (0-359 degrees) turns the DISPLAY of each route (a presentation parameter); it is not sent to the quantum device",
            "deadline_risk": "4 January is 2 days away and needs an AWS account with Braket enabled first (section aws_account); if the account is not ready, the run moves, nothing else breaks",
            "statuses": {"plan": "done", "aws_run": "not started, owner only"}},
        "tleibniz_os": {
            "machine": "tleibniz_OS", "qubits_as_told": 756, "card": 14, "tiles_of_12": 63,
            "search_words": [{"word": "大人(カードゲーム)", "meaning": "adult players, card game"}, {"word": "子供(ボードゲーム)", "meaning": "child players, board game"}],
            "age_note": "the app is adults-only (18+) as decided by the owner; the child word is a game theme, not a child user, and no one under 18 is a target audience",
            "search_engine_itself": "not chosen (open decision): a search word is only an input until an engine is chosen",
            "statuses": {"plan": "done", "aws_run": "after the lenia_OS run"}},
        "aws_account": {
            "who": "the owner only: Claude cannot create an account, accept terms or enter payment details",
            "steps": ["1. Sign up at the AWS site with an e-mail address you control (it is never written in this repository or in a chat)", "2. Add a payment method and complete identity verification; this can take time", "3. Turn on multi-factor authentication for the root user and then stop using the root user for daily work; create no root access keys",
                      "4. Create a daily-work user with IAM Identity Center (single sign-on) and give it only the Braket permissions and an S3 bucket for results", "5. In Billing set a budget alert (for example 3,000 yen), and in Braket set a spending limit per device", "6. In the console check: the device's region, its availability window and the current per-task and per-shot prices",
                      "7. On your own machine: pip install amazon-braket-sdk and sign in with SSO; the runner never reads a key from a file of this repository"],
            "not_to_do": ["no key, token, account number or e-mail address in the repository, the app or a chat", "no AWS key inside the iOS app: the app talks to a backend you control"]},
        "ios_swift_distribution": {
            "who": "the owner only for the Apple account, payment and submission; the attached Mac has Xcode, so the build runs there",
            "steps": ["1. Join the Apple Developer Program (reported: a yearly fee; check the current price) with your own Apple ID", "2. In Xcode create the app (SwiftUI, bundle id of your choice), sign it with your own team", "3. Write the browser view with WKWebView, the search-engine chooser and the three-card chooser (logic first, with unit tests)",
                      "4. Create the app record in App Store Connect: price 1,500 yen as decided (provisional), age rating 18+, privacy answers, support page", "5. TestFlight: internal testers first, then external", "6. Submit for App Review; a rejection is information, not a failure", "7. Backend for AWS: a small API you control (for example API Gateway + Lambda); the app never holds an AWS key"],
            "rights_checks_before_submission": ["the wig photo and third-party pictures are not in the app", "no third-party logos", "the tarot is entertainment, not advice", "no in-game points presented as money"],
            "statuses": {"plan": "done (also in play/ios_release_plan.json)", "swift_scaffold": "not started: I can write it as a Swift package with tests to run on the attached Mac, if you want", "submission": "not started, owner only"}},
        "order": ["2 Jan: this plan", "3 Jan: the owner opens the AWS account (steps 1-6)", "4 Jan (target): lenia_OS on IQM Emerald, 2 tasks", "after that: tleibniz_OS search words and its run", "from 15 Jan: the 256-qubit Cure-BMI test on IonQ Forte (reading B)", "in parallel: the Swift scaffold and the App Store Connect record"],
        "rules": ["R1 simulator first", "R2 spending limit first", "R4 no key, account number or address anywhere", "R5 the holder signs; Claude never signs", "R6 no promise of a shot duration", "R7 744, 756 and 256 are task counts", "R9 publishing is the owner's decision"]}


def main():
    (ROOT / "play/jan_plan.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/jan_plan.json")


if __name__ == "__main__":
    main()
