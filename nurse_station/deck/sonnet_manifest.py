#!/usr/bin/env python3
"""Builds play/sonnet_browser_manifest.json: the SHA-256 of every Sonnet Browser deliverable, facts recomputed for 136 qubits, and EMPTY signature slots. It is a list a receiver can use to detect tampering; nothing is deployed and nothing is signed here.

  python deck/sonnet_manifest.py"""
import hashlib
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
ARTIFACTS = ["play/red_shop_lab.html", "play/poster_plan.html", "play/poster_v2.html", "play/poster_v3.html", "play/poster_v4.html", "play/poster_math.html", "play/harp_meeting.html", "play/botanical_menu.html", "play/eye_gadget.svg", "play/sonnet_ios_plan.json", "play/signing_prep.json", "play/shop_interior_deck.pptx", "play/shop_window_art.png", "play/shop_window_art.svg", "play/gemred_portrait.png", "play/gemred_portrait.svg", "play/aws_plan.json", "play/pricing_estimate.json", "play/ios_release_plan.json", "play/front_end_sheets.html", "play/front_end_sheets.json", "play/pedestal_game.html", "play/pedestal_game.json", "play/pedestal_play.html", "play/pedestal_play.json", "play/pedestal_soroban.html", "play/pedestal_soroban.json", "play/sha_n_plan.json", "play/soroban_88.html", "play/soroban_88.json", "play/bcrn_game.json", "play/bcrn_deck.pptx", "play/two_shot_plan.json", "play/jan_plan.json", "play/b_schedule.json", "play/b_results_template.json", "play/search_dataset_sample.json", "play/b_gcp_plan.json", "play/gcp_signer_plan.json", "play/sigma_botanical.json", "play/oneshot_budget.json", "play/updoll_credits.json", "play/sonnet_browser_spec.json", "play/alto_clef_lesson.json", "play/alto_clef_lesson.html", "play/treble_bass_lesson.json", "play/treble_bass_lesson.html", "play/era_solitaire.json", "play/era_solitaire.html", "play/era_play.json", "play/era_play.html", "docs/era_play_script.md", "docs/voting_design.md", "play/voting_design.json", "deck/vote_tally.py", "deck/vote_local_server.py", "play/art/owner_ipad_art_1.webp", "play/art/owner_ipad_art_2.webp", "play/art/provenance.json", "docs/aws_next_steps.md", "deck/fairy_life_hub.py", "play/fairy_life_hub.html", "play/fairy_life_hub.json", "deck/figure_draw.py", "deck/mr_stage.py", "play/mr_stage.html", "play/mr_stage.json", "deck/outfit_data.py", "deck/outfit_picker.py", "play/outfit_picker.html", "play/outfit_picker.json", "deck/hologram_duty_free.py", "play/hologram_duty_free.html", "play/hologram_duty_free.json", "deck/rumour_sugoroku.py", "play/rumour_sugoroku.html", "play/rumour_sugoroku.json", "docs/rumour_sugoroku_brief.md", "deck/save_code.py", "deck/dashboard_decks.py", "play/dashboard_decks.html", "play/dashboard_decks.json", "deck/fairy_travel_start.py", "play/fairy_travel_start.html", "play/fairy_travel_start.json", "deck/fairy_travel_design.py", "play/fairy_travel_design.json", "docs/fairy_travel_design.md", "deck/skincare_education.py", "play/skincare_education.json", "docs/skincare_education.md", "deck/fairy_shampoo_profiles.py", "play/fairy_shampoo_profiles.json", "docs/fairy_shampoo_profiles.md", "deck/colour_magician.py", "play/colour_magician.html", "play/colour_magician.json", "deck/first_games.py", "play/first_games.html", "play/first_games.json", "deck/note_to_luna6.py", "play/note_to_luna6.json", "docs/note_to_luna6.md", "deck/door_hanger.py", "docs/aws_run_day.md", "play/aws_run_schedule.json", "play/aws_run_schedule.ics", "docs/poster_inspection.md", "play/poster_inspection.json", "docs/ideal_realm_notes.md", "play/ideal_realm_poster.svg", "play/ideal_realm_poster.json", "deck/braket_runner_template.py", "deck/tarot_back.py", "deck/tarot_back_trace.py", "deck/tarot_back_silhouette.json", "play/tarot_back.json", "play/tarot_back_gallery.html", "play/kids_clefs_and_circles.json", "play/kids_clefs_and_circles.html", "ios/FairyLessons/Package.swift", "ios/FairyLessons/Sources/FairyLessons/StaffMath.swift", "ios/FairyLessons/Tests/FairyLessonsTests/FairyLessonsTests.swift", "docs/sonnet_browser_spec.md", "play/layer_council.json", "ios/BcrnStore/Package.swift", "ios/BcrnStore/README.md", "ios/BcrnStore/Sources/BcrnStore/Keccak.swift", "ios/BcrnStore/Sources/BcrnStore/Sha356.swift", "ios/BcrnStore/Sources/BcrnStore/ShotResults.swift", "ios/BcrnStore/Sources/BcrnStore/SignedFile.swift", "ios/BcrnStore/Sources/BcrnStore/ResultStore.swift", "ios/BcrnStore/Tests/BcrnStoreTests/BcrnStoreTests.swift", "play/sha_circuits/check_n72.qasm", "play/sha_circuits/check_n73.qasm", "play/sha_circuits/check_n74.qasm", "backend/aws/static_hosting.cfn.yaml", "docs/papers/sonnet_browser_paper.md"]


def facts_136():
    n = 136
    c = -(-n // 12)
    return {"qubits": n, "factors": "2^3·17", "cards_of_12": c, "spare": 12 * c - n, "digits_of_states_2_pow_n": len(str(2 ** n)), "digits_of_bytes_at_16_per_amplitude": len(str(2 ** n * 16)), "classical_simulation_possible": False}


def build():
    arts = []
    for p in ARTIFACTS + sorted(str(q.relative_to(HERE)) for q in (HERE / "play/qcard12").glob("qcard12_*.json")):
        b = (HERE / p).read_bytes()
        arts.append({"path": p, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)})
    canon = json.dumps(arts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"format": "sonnet-manifest/1", "isProvisional": True,
            "note": "A list of SHA-256 hashes so a receiver can detect tampering. Nothing is deployed and nothing is signed here; the signature slots are empty and the holder's own key is used later. No token, key or address is in this file.",
            "artifacts": arts, "manifest_digest_sha256": hashlib.sha256(canon.encode("utf-8")).hexdigest(), "facts_136_qubits": facts_136(),
            "signatures": {"ed25519_holder": None, "signed_by_claude": False, "chair_signs": False},
            "distribution": {"target": "a cure-api server (a plan)", "deployed": False, "claude_has_server_access": False, "tokens_in_bundle": False, "method": "read-only static files; the receiver recomputes the hashes"}}


if __name__ == "__main__":
    (HERE / "play/sonnet_browser_manifest.json").write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote play/sonnet_browser_manifest.json")
