#!/usr/bin/env python3
"""Machine-readable summary of docs/sonnet_browser_spec.md, computed from the other records so that the document and the records cannot drift apart (a test compares them).
Design only: nothing is signed, deployed, paid or created here.
  python deck/sonnet_spec.py   # writes play/sonnet_browser_spec.json"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = lambda rel: json.loads((ROOT / rel).read_text(encoding="utf-8"))
HOLDER_ONLY = (("sign", "holder", "own Ed25519 key; deck/sign_measured_file.py"), ("deploy", "owner", "the consoles; Claude cannot connect"), ("spend_money", "owner", "the owner's payment methods; no payment or reminder by Claude"),
               ("hold_secret", "owner", "Secret Manager or the device keychain; never in a repository, the app or a chat"), ("create_account", "owner", "AWS, Apple, Google, Cloudflare; multi-factor; no daily use of root"),
               ("change_real_permissions", "human holder", "outside the game; the in-game approval by lenia_OS is different"), ("hide_signing_authority", "not done", "open signer registry instead (not started)"), ("update_cryptocurrency", "not done", "BCRN_File stays an in-game card"))


def build():
    pr, gcp, sig, cou, ob, ud, ios = J("play/pricing_estimate.json"), J("play/gcp_signer_plan.json"), J("play/sigma_botanical.json"), J("play/layer_council.json"), J("play/oneshot_budget.json"), J("play/updoll_credits.json"), J("play/ios_release_plan.json")
    fee = pr["app_at_owner_price"]["standard_fee"]
    low = pr["app_at_owner_price"]["small_business_fee_reported"]
    return {"format": "sonnet-spec/1", "isProvisional": True, "document": "docs/sonnet_browser_spec.md",
            "note": "Design only, provisional, not advice. Nothing is signed, deployed, paid or created from here.",
            "app": {"platform": "iOS only", "age": "18+ only", "price_incl_tax_yen": pr["app_inputs"]["price_incl_tax"], "price_in_ios_plan_yen": ios["owner_decisions_as_told"]["price_incl_tax_yen"]},
            "cost_model": {"dev_hours": pr["app_inputs"]["dev_hours"], "dev_hourly_yen": pr["app_inputs"]["dev_hourly_yen"], "total_cost_yen": fee["total_cost"], "breakeven_units_standard_fee": fee["breakeven_units"], "breakeven_units_reported_low_fee": low["breakeven_units"]},
            "google_cloud_trial": {k: gcp["gcp_trial_as_shown"][k] for k in ("credit_yen", "used_yen", "expires", "project_name", "yen_per_usd_implied_if_300_usd")},
            "botanical_tiers": [t["code_prefix"] for t in sig["tiers"]], "era": "adopted as it is, no extra number code",
            "council": {"coordinator": cou["coordinator"], "forbidden_actions": cou["never_delegated"], "denied_combinations": len(cou["roles"]) * len(cou["layers"]) * len(cou["never_delegated"])},
            "holder_only_procedures": [{"procedure": a, "who": b, "how": c} for a, b, c in HOLDER_ONLY],
            "one_shot": {"implied_yen_per_usd": ob["implied_yen_per_usd"], "per_layer_round_yen": ob["per_layer_round"]["yen_by_device"], "is_a_price": False},
            "bcrn_file": {"yen_price": None, "in_game_start_points": 1400, "decided": "2027-01-02, approved by the owner", "unit": "game points, not yen", "sale_listing_or_price_maintenance": "not done", "cryptocurrency_update": "not done"},
            "updoll_credits": {"earn": ud["earn"], "spend": ud["spend"], "daily_cap": ud["daily_cap"], "never": ud["never"]},
            "design_language_from_the_image_in_words": ["warm greige, grainy background", "black satin ribbon", "record-disc emblem with radial ticks and a dusty rose label", "handwritten wordmark with a small note in the B", "GENESIS MESH as a thin sub-label"],
            "image_handling": {"stored": False, "third_party_photo": True, "caption_with_an_estate_trademark_and_permission_statement_reused": False, "real_person_as_speaker": False},
            "statuses": {"spec": "written, provisional", "swift_app_shell": "not started", "backend_exposed": "no: loopback only", "signing": "holder only", "deploy": "owner only", "payment": "owner only"}}


def main():
    (ROOT / "play/sonnet_browser_spec.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/sonnet_browser_spec.json")


if __name__ == "__main__":
    main()
