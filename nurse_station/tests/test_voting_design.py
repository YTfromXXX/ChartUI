import importlib.util
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


vd, ep = _load("deck/voting_design.py"), _load("deck/era_play.py")
J = json.loads((NS / "play/voting_design.json").read_text(encoding="utf-8"))
DOC = (NS / "docs/voting_design.md").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def borda(ballots, weights=(3, 2, 1)):
    """An independent calculation (in the test only): ballots = [(voters, [first, second, third])]."""
    s = {}
    for n, r in ballots:
        for w, g in zip(weights, r):
            s[g] = s.get(g, 0) + n * w
    return s


def test_committed_record_is_what_the_builder_produces():
    assert J == vd.build()


def test_the_worked_example_is_recomputed_independently_and_matches_the_document():
    w = J["worked_example"]
    ballots = [(b["voters"], b["ranking"]) for b in w["ballots"]]
    s = borda(ballots)
    assert s == w["scores"] == {"ロック": 53, "ポップス": 48, "ジャズ": 41, "クラシック": 8}
    assert sum(n for n, _ in ballots) == w["voters"] == 25 and w["voters"] >= J["scoring"]["minimum_voters_to_publish"]
    top3 = [g for g, _ in sorted(s.items(), key=lambda kv: -kv[1])[:3]]
    assert top3 == w["published_top3"] == ["ロック", "ポップス", "ジャズ"]
    assert w["other_decade_voters"] == 12 < J["scoring"]["minimum_voters_to_publish"] and w["other_decade_published"] is False
    for need in ("10×3 + 8×2 + 7×1 = **53**", "10×1 + 8×3 + 7×2 = **48**", "10×2 + 7×3 = **41**", "8×1 = **8**", "1 位 ロック、2 位 ポップス、3 位 ジャズ", "12 人なら、**公開しない**"):
        assert need in DOC
    assert all(g in ep.GENRES for _, r in ballots for g in r) and w["decade"] in ep.DECADES


def test_every_vote_in_the_example_is_a_valid_ballot_under_the_real_rules():
    for b in J["worked_example"]["ballots"]:
        assert ep.check_music(J["worked_example"]["decade"], b["ranking"]) == (True, "ok")


def test_the_design_uses_the_same_choices_as_the_ballot_in_the_play():
    b = J["ballot"]
    assert b["decades"] == ep.DECADES and b["genres"] == ep.GENRES and b["slots"] == 3 and b["cells"] == 7 * 12 == 84 and b["closed_choices_only"] is True
    assert J["scoring"]["weights"] == [3, 2, 1] and len(J["scoring"]["weights"]) == b["slots"]


def test_the_example_request_in_the_document_is_accepted_by_the_real_ballot_rules():
    body = json.loads(re.search(r"```json\n(\{.*?\})\n```", DOC, re.S).group(1))
    assert set(body) == set(J["api"]["post"]["body_fields"]) == {"ballot", "period", "decade", "genres"}
    assert body["ballot"] == J["ballot"]["id"] and re.fullmatch(r"\d{4}-W\d{2}", body["period"]) and ep.check_music(body["decade"], body["genres"]) == (True, "ok")
    assert len(json.dumps(body, ensure_ascii=False).encode("utf-8")) < J["api"]["post"]["max_body_bytes"] == 1024


def test_nothing_personal_is_collected_and_the_api_has_no_identity_field():
    assert J["collected"] == ["ballot kind", "period (week)", "decade", "1 to 3 genres"]
    for x in ("stored IP address", "device identifier", "account", "e-mail", "location", "advertising id", "free text"):
        assert x in J["not_collected"]
    assert not {"ip", "email", "user", "user_id", "device_id", "name", "phone", "lat", "lng", "text", "comment"} & set(J["api"]["post"]["body_fields"])
    assert J["dedupe"]["raw_identifier_stored"] is False
    assert J["dedupe"]["kept_until_days_after_period_end"] == 7 and "7 日" in DOC and "20 人未満" in DOC and "1 KB" in DOC
    assert "discarded (not stored)" in J["api"]["post"]["attestation"] and J["api"]["post"]["responses"] == [202, 400, 403, 409, 429] and J["api"]["post"]["current_week_only"] is True


def test_p1_is_implemented_and_nothing_beyond_it_is():
    assert J["status"].startswith("P1 implemented") and "not deployed" in J["status"] and "production attestation, hosting, signing routine and legal review are NOT done" in J["status"]
    assert [p["status"] for p in J["phases"]] == ["done", "done (in memory, not deployed)", "not started", "not started"]
    assert len(J["not_implemented_on_purpose"]) == 4 and "the default verifier refuses everything" in J["not_implemented_on_purpose"][0]
    code = [p.name for p in (NS / "deck").glob("*.py")] + [p.name for p in (NS / "ios").rglob("*.swift")]
    if (NS / "backend").exists():
        code += [p.name for p in (NS / "backend").rglob("*") if p.is_file()]
    assert sorted(n for n in code if re.search(r"tally|vote_|ballot_server|aggregat|worker", n, re.I)) == ["vote_local_server.py", "vote_tally.py"]      # exactly the two files, and no deployment or host files
    deploy = [f for pat in ("wrangler*", "serverless*", "Dockerfile*", "template.y*ml", "*.cfn.y*ml") for f in NS.rglob(pat) if "node_modules" not in f.parts]
    assert not [f for f in deploy if re.search(r"ballot|vote|/v1/ballots", f.read_text(encoding="utf-8"), re.I)]                       # no deployment file for the vote (an unrelated, older Worker for mail pairing exists)
    assert "P1 まで実装済み" in DOC and "どこにも置いていない" in DOC and "すべて拒否する" in DOC and "`403`(端末認証に失敗)" in DOC and "今週」だけ" in DOC


def test_manga_is_not_tallied_and_the_refused_and_never_lists_are_kept():
    assert J["manga"]["tallied"] is False and J["manga"]["free_text_tally_recommended"] is False and "third-party works" in J["manga"]["reason"]
    for x in ("money, prizes, lotteries or points in exchange for votes", "identifying a person", "votes by children", "a claim of a public popularity ranking", "links to cryptocurrency, markets or prices"):
        assert x in J["never"]
    for need in ("お金、景品、抽選、ポイントの付与", "本人の特定", "世の中の人気ランキング", "子どもの投票", "自由記入の集計の公開", "暗号通貨、市場、価格との結びつき", "自由記入の集計は、勧めない"):
        assert need in DOC
    assert "世の中全体の人気ではありません" in J["publication"]["required_wording"] and J["publication"]["required_wording"] in DOC


def test_publication_reuses_the_signing_design_and_nobody_but_the_holder_signs():
    p = J["publication"]
    assert p["static_signed_json"] is True and p["host"] == "cure-api.com" and p["public_key_host"] == "sig2.online" and "Claude never signs" in p["signer"] and "nothing shown if it fails" in p["app_verifies"]
    assert J["options"]["A"].startswith("Cloudflare Workers") and "recommended" in J["options"]["A"] and "project sonnet-browser" in J["options"]["B"]


def test_document_has_all_sections_and_says_it_is_not_advice():
    assert re.findall(r"^## (\d+)\.", DOC, re.M) == [str(i) for i in range(14)]
    assert "助言ではない" in DOC and "私は助言できない" in DOC and "未確認" in DOC
    assert "法律の専門家に確認" in DOC and J["not_advice"].startswith("legal and privacy questions are not answered here")
    txt = DOC + json.dumps(J)
    for pat in ("AKIA", "@gmail", "@icloud", "BEGIN ", "sk-", "AIza", "516816"):
        assert pat not in txt


def test_paper_records_the_voting_design():
    for need in ("voting_design", "みんなの票を集計する投票", "設計だけ", "最低人数", "ボルダ"):
        assert need in PAPER
