#!/usr/bin/env python3
"""Record of 2 January: the owner's real Google Cloud trial figures (from the owner's screenshot), the Swift result store, and what was NOT built around signing authority and cryptocurrency.
Checklists and arithmetic only; Claude has no access to any cloud account. No project number, key or address is written here.
  python deck/gcp_signer_plan.py   # writes play/gcp_signer_plan.json"""
import datetime
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
TODAY = datetime.date(2027, 1, 2)
EXPIRES = datetime.date(2027, 3, 6)
CREDIT_YEN, USED_YEN = 47762, 0


def build():
    days = (EXPIRES - TODAY).days
    rate = round(CREDIT_YEN / 300, 1)
    return {
        "format": "gcp-signer-plan/1", "isProvisional": True,
        "note": "Arithmetic and checklists only. Claude has no access to any cloud account. The trial figures are the owner's own, read from the owner's screenshot; what happens when the trial ends is NOT verified (use the 'What happens when trial ends?' link). Not advice.",
        "gcp_trial_as_shown": {"state": "Free Trial", "credit_yen": CREDIT_YEN, "used_yen": USED_YEN, "expires": EXPIRES.isoformat(), "days_left_from_2_jan": days, "project_name": "sonnet-browser", "project_id_written_here": False,
                               "yen_per_usd_implied_if_300_usd": rate, "implied_rate_note": "derived from 47,762 yen being the 300 USD credit; it is not an exchange-rate guarantee"},
        "as_budget_parameters": {"purpose": "the trial as a parameter set for the plans, not as money to spend", "suggested_own_cap_yen": 3000, "alert_percentages": [50, 90, 100], "alert_yen": [1500, 2700, 3000],
                                 "rules": ["set the budget alerts before enabling any API (the 'Set up budget alerts' link on the same page)", "do not press Upgrade until you have decided: a trial is meant to stop by itself at the end (unverified)", "enable only the APIs you use", "keys go to Secret Manager; none in this repository, the app or a chat", "no payment is taken by Claude and no reminder about payment is sent"],
                                 "effect_on_other_plans": {"ionq_reading_b_usd": 14.6, "ionq_reading_b_yen_at_implied_rate": round(14.6 * rate), "ionq_reading_a_usd": 182.6, "ionq_reading_a_yen_at_implied_rate": round(182.6 * rate), "ionq_reading_a_within_30000_yen": round(182.6 * rate) <= 30000, "note": "the trial credit is for Google Cloud; it does not pay AWS"}},
        "swift_package": {"path": "ios/BcrnStore", "what": "write-once on-device storage of result files with a SHA-356 container and SHA-256 record, schedule checking, and Ed25519 verification (verify only)", "tests": "11 XCTest cases, passing on Linux with Swift 6.0.3; values match Python (tests/test_bcrn_store_vectors.py keeps them in step)",
                          "not_compiled_here": "the CryptoKit branch (Apple platforms): run `swift test` once on the Mac", "never": ["no signing", "no private key", "no network", "no third-party package"]},
        "what_was_not_built": [
            {"asked": "a 'hidden place' method for moving signing authority among the 3D AIs", "why_not": "hiding where signing authority lives, and giving it to AIs, removes the one thing that makes a signature mean something: a named holder who can be asked and can revoke. The standing rules are that holders sign, Claude never signs and Luna-6 cannot sign",
             "instead": "an OPEN signer registry: public keys only, each with the holder's role and a start date; a key change is a statement signed by the OLD key naming the new public key (and a separate statement revoking the old one), published on sig2.online. AIs may draft, check and verify; they never hold a key. Not started: say if you want it written"},
            {"asked": "updating a classic cryptocurrency with Botanical_CRN_File", "why_not": "BCRN_File stays an in-game card: points, not money, no price, no sale, no listing, not a token (paper section 13 and P6). Changing another cryptocurrency is outside this project and outside the game", "instead": "nothing; the card stays in the game"}],
        "sigma_coordinate_space": {"status": "open", "my_reading": "sigma-2 = the holder's Ed25519 signature layer (domain sig2.online)", "not_done": "no coordinates were invented and none were written into any file. Tell me which coordinate system you mean (and its axes) and I will record it"},
        "next": ["your AWS shot check by tomorrow night (JST)", "run `swift test` once on the Mac for the CryptoKit branch", "decide whether I write the open signer registry", "decide the search engine and the Swift app shell (P4)", "P3: ask the gemFairies (yours)"],
        "statuses": {"plan": "done", "swift_package": "done on Linux, CryptoKit branch untested", "signer_registry": "not started", "signing": "holder only"}}


def main():
    (ROOT / "play/gcp_signer_plan.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/gcp_signer_plan.json")


if __name__ == "__main__":
    main()
