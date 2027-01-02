import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("sonnet_ios_plan", NS / "deck/sonnet_ios_plan.py")
sp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sp)
P = sp.load()


def test_plan_is_valid_design_only_and_nothing_is_built_signed_or_published():
    assert sp.check(P) is True
    assert "DESIGN only" in P["note"] and "no Swift APP was compiled" in P["note"] and P["distribution"]["i_can_sign_or_publish"] is False
    assert len(P["not_built"]) == 6 and "the Xcode project and any Swift code" in P["not_built"] and "signing, provisioning and App Store publication" in P["not_built"]
    root = NS.parent
    assert not list(root.glob("**/*.xcodeproj"))
    # the iOS APP is not built: the only Swift allowed is the two LIBRARIES (ios/BcrnStore, ios/FairyLessons), which has no app entry point, no UI and no network
    swift = sorted(str(q.relative_to(root / "nurse_station")) for q in (root / "nurse_station").glob("**/*.swift") if ".build" not in q.parts)
    allowed = ["ios/BcrnStore/Package.swift", "ios/BcrnStore/Tests/BcrnStoreTests/BcrnStoreTests.swift"] + ["ios/BcrnStore/Sources/BcrnStore/" + n for n in ("Keccak.swift", "Sha356.swift", "ShotResults.swift", "SignedFile.swift", "ResultStore.swift")]
    allowed += ["ios/FairyLessons/Package.swift", "ios/FairyLessons/Sources/FairyLessons/StaffMath.swift", "ios/FairyLessons/Tests/FairyLessonsTests/FairyLessonsTests.swift"]
    assert swift == sorted(allowed)
    code = "\n".join((root / "nurse_station" / q).read_text(encoding="utf-8") for q in swift)
    assert not any(w in code for w in ("@main", "import SwiftUI", "import UIKit", "UIApplication", "WKWebView", "URLSession")) and not list(root.glob("ios/**/*.swift"))


def test_three_decisions_are_left_open_with_nothing_chosen_for_the_owner():
    od = P["open_decisions"]
    assert [d["id"] for d in od] == ["search_engine", "pptx_route", "first_release"] and all(d["chosen"] is None and len(d["options"]) == 3 for d in od)
    assert any("TestFlight" in o for o in od[2]["options"]) and any("sonnet://search/" in o for o in od[0]["options"])
    assert P["app"]["canonical_source"] == "ple-harness: sonnet-browser/" and P["app"]["frozen_copy"] == "desktop/sonnet"
    if (NS.parent / "desktop").exists():                                   # the NurseStation mirror holds only nurse_station/
        assert (NS.parent / "desktop/sonnet/README.md").exists()


def test_courses_sum_to_38_hours_certify_nothing_and_are_not_national_exam_preparation_and_the_exam_is_the_invented_one():
    c = P["courses"]
    assert c["hours_total"] == 38 and [x["hours"] for x in c["items"]] == [20, 18] and c["qualification"] is False and "国家試験とは無関係" in c["note"]
    assert [x["title"] for x in c["items"]] == ["美容師テスト学科(架空のシミュレーション)", "サロンアシスタント応用デザイン基礎講座"]
    assert P["exam"]["source"] == "play/wig_exam.json" and (NS / P["exam"]["source"]).exists() and P["exam"]["upload"] is False and P["exam"]["real_participants"] is False
    assert "any brand named in pictures the owner sent" in c["not_affiliated_with"]


def test_the_role_matrix_only_the_owner_touches_keys_viewers_only_read_and_gem_agents_have_no_settings():
    m = P["auth"]["matrix"]
    assert list(m) == ["owner", "teacher", "assistant", "viewer", "gem_agent"] and all(list(r) == P["auth"]["folders"] for r in m.values())
    assert [r for r in m if m[r]["keys"] != "none"] == ["owner"] and m["gem_agent"]["settings"] == "none" and all(v != "write" for v in m["viewer"].values()) and m["teacher"]["keys"] == m["assistant"]["keys"] == "none"
    a = P["auth"]
    assert a["factors_required"] == 2 and a["sensitive_changes_need_two_factors"] is True and a["address_slots"] == ["{ADDRESS_A}", "{ADDRESS_B}"]
    k = a["keys"]
    assert k["in_repo"] is False and k["in_app_bundle"] is False and k["logged"] is False and k["sent_by_the_app"] is False and k["stored_in"] == "device keychain, entered by the user"


def test_no_key_address_trademark_or_third_party_picture_and_the_design_cards_are_calm():
    blob = json.dumps(P, ensure_ascii=False)
    for w in ("@", "sk-", "Marilyn", "マリリン", "IBM", "POP PASS", "MINX", "LAVIEL", "今すぐ", "限定", "催促", "お会計"):
        assert w not in blob, w
    ap = P["assets_policy"]
    assert ap["third_party_ads_used"] is False and ap["trademark_statements_copied"] is False and ap["sexualized_images_in_the_app"] is False and ap["owner_images_need_use_record"] is True and ap["code_drawn_only"] is True
    ui = P["ui_design_basics"]
    assert len(ui["cards"]) == 8 and ui["timer"] is False and ui["score_pressure"] is False and ui["cards"][-1]["name"] == "ゆっくりした動き" and "点滅なし" in ui["cards"][-1]["exercise"]
    assert not list((NS / "play").glob("*.webp")) and not list((NS / "play").glob("*.jpg")) and not [q for q in (NS / "play").glob("*.png") if q.name not in ("shop_window_art.png", "gemred_portrait.png")]


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["app"].update(stores_personal_data=True), "iOS app"), (lambda p: p["open_decisions"][0].update(chosen="x"), "open decisions"), (lambda p: p["open_decisions"][1]["options"].pop(), "open decisions"),
    (lambda p: p["courses"].update(hours_total=40), "38 hours"), (lambda p: p["courses"]["items"][0].update(hours=30), "38 hours"), (lambda p: p["courses"].update(qualification=True), "38 hours"),
    (lambda p: p["courses"].update(note="資格です"), "national-exam"), (lambda p: p["exam"].update(upload=True), "invented stylist test"), (lambda p: p["ui_design_basics"].update(timer=True), "calm"),
    (lambda p: p["ui_design_basics"]["cards"].pop(), "calm"), (lambda p: p["auth"]["matrix"]["viewer"].update(courses="write"), "owner touches|viewers"), (lambda p: p["auth"]["matrix"]["teacher"].update(keys="read"), "only the owner"),
    (lambda p: p["auth"]["matrix"]["gem_agent"].update(settings="read"), "only the owner"), (lambda p: p["auth"].update(factors_required=1), "two factors"), (lambda p: p["auth"]["keys"].update(in_repo=True), "two factors"),
    (lambda p: p["auth"].update(address_slots=["a" + chr(64) + "b.example", "{ADDRESS_B}"]), "two factors|address"), (lambda p: p["distribution"].update(i_can_sign_or_publish=True), "cannot sign"),
    (lambda p: p["distribution"].update(first_route="App Store"), "cannot sign|TestFlight"), (lambda p: p["assets_policy"].update(third_party_ads_used=True), "no third-party ads"), (lambda p: p["assets_policy"].update(sexualized_images_in_the_app=True), "no third-party ads"),
    (lambda p: p["not_built"].pop(), "six things"), (lambda p: p["guards"].pop(), "six things|eight guards"), (lambda p: p.update(note="plan"), "must state"), (lambda p: p["gem_lanes"].update(red="Marilyn の広告"), "banned"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises(sp.PlanError, match=needle):
        sp.check(p)
