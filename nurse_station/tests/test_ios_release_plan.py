import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("ios_release_plan", NS / "deck/ios_release_plan.py")
rp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(rp)
D = json.loads((NS / "play/ios_release_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
CFN = (NS / "backend/aws/static_hosting.cfn.yaml").read_text(encoding="utf-8")


def test_the_plan_is_current_checked_and_states_nothing_is_submitted_deployed_signed_or_published():
    assert D == rp.build() and rp.check(D) is True
    assert D["statuses"] == {"submitted_to_app_store": False, "deployed_to_aws": False, "deployed_to_google_cloud": False, "signed": False, "published": False, "tested_on_a_device": False}
    for need in ("PREPARATION ONLY", "no Apple or cloud account and no keys", "general knowledge and unverified", "No key, token, account number or address is stored"):
        assert need in D["note"]
    blob = json.dumps(D, ensure_ascii=False) + CFN
    for bad in ("AKIA", "@gmail", "@icloud", "BEGIN PRIVATE", "今すぐ", "期間限定", "残りわずか。", "https://", "aws_secret"):
        assert bad not in blob


def test_store_draft_is_within_the_usual_limits_and_makes_no_overclaim():
    f = D["store_metadata_draft"]["fields"]
    assert all(len(f[k]) <= lim for k, lim in rp.LIMITS.items()) and D["store_metadata_draft"]["is_draft"] and D["store_metadata_draft"]["rewrite_before_submitting"]
    text = " ".join(f.values())
    for bad in ("量子コンピューターで", "資格", "治る", "診断", "今すぐ", "限定", "必ず", "No.1", "1位"):
        assert bad not in text
    assert "休んでもかまいません" in text and "(計画)" in text


def test_the_age_rating_does_not_unlock_sexual_content_and_the_positions_are_stated():
    a = D["age_stance"]
    assert a["owner_decision"] == "adults only" and a["rating_unlocks_sexual_content"] is False and a["sexual_content_in_app"] is False and "not sexual or violent exploitation" in a["reason"]
    p = D["anthropic_position"]
    assert p["speaks_for_anthropic"] is False and p["has_inside_knowledge_of_funding_or_leadership_decisions"] is False and p["affiliation_claimed"] is False and "not verified" in p["named_real_persons"]
    assert D["owner_decisions_as_told"]["priority"] == "front-end design first" and D["core_premise"]["front_end_first"] is True


def test_the_equals_placement_is_two_equal_centred_rows_and_not_tested_on_a_device():
    mr = D["mr_equals"]
    rows = {r: sorted(f["x"] for f in mr["fairies"] if f["row"] == r) for r in (0, 1)}
    assert rows[0] == rows[1] == [-0.6, -0.3, 0.0, 0.3, 0.6] and mr["row_length_m"] == 1.2 and mr["centre"] == {"x": 0.0, "y": 1.5}
    assert {f["y"] for f in mr["fairies"]} == {1.7, 1.3} and {f["z"] for f in mr["fairies"]} == {-2.0} and mr["tested_on_a_device"] is False and mr["faces"].startswith("none")


def test_backend_template_is_private_read_only_behind_cloudfront_and_the_other_two_are_honest():
    for need in ("BlockPublicAcls: true", "BlockPublicPolicy: true", "IgnorePublicAcls: true", "RestrictPublicBuckets: true", "BucketOwnerEnforced", "SSEAlgorithm: AES256", "OriginAccessControl", "redirect-to-https", "AllowedMethods: [GET, HEAD]", "AWS:SourceArn", "Strict", "default-src 'none'", "DeletionPolicy: Retain"):
        assert need in CFN
    for bad in ("Principal: \"*\"", "s3:PutObject", "s3:DeleteObject", "AccessControl: PublicRead", "AKIA"):
        assert bad not in CFN
    b = D["backend"]
    assert b["aws"]["linted"] is True and b["aws"]["deployed"] is False and b["google_cloud"]["validated"] is False and b["google_cloud"]["deployed"] is False
    assert "not for selling an iOS app" in b["aws_marketplace"] and b["quantum_runs_are_backend_of_the_app"] is False


@pytest.mark.skipif(shutil.which("cfn-lint") is None, reason="cfn-lint is not installed")
def test_cfn_lint_finds_nothing():
    r = subprocess.run(["cfn-lint", str(NS / "backend/aws/static_hosting.cfn.yaml")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_glossary_persona_layer_ladder_and_engagement_rules_and_the_paper_section():
    assert len(D["symbol_glossary"]) == 10 and D["symbol_glossary"][0]["symbol"] == "=" and len(D["persona_evidence_layer"]["rules"]) == 5 and "実在の人物を話し手にしない" in D["persona_evidence_layer"]["rules"]
    assert [x[0] for x in D["automation_ladder"]] == ["1", "2", "3"] and "最後の手段" in D["automation_ladder"][2][1]
    assert any("圧力でしない" in r for r in D["engagement_rules"]) and any("許諾のある写真" in r for r in D["engagement_rules"])
    assert "## 10. iOS 配布の準備とバックエンド(計画)" in PAPER and "Anthropic の代弁はせず" in PAPER and "年齢の区分は、性的な表現を許すものではない" in PAPER and "`play/ios_release_plan.json`" in PAPER
