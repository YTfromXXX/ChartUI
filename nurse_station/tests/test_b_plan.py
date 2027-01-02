import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


bs, sd, gp = _load("deck/b_schedule.py"), _load("deck/search_dataset.py"), _load("deck/b_gcp_plan.py")
S = json.loads((NS / "play/b_schedule.json").read_text(encoding="utf-8"))
T = json.loads((NS / "play/b_results_template.json").read_text(encoding="utf-8"))
DS = json.loads((NS / "play/search_dataset_sample.json").read_text(encoding="utf-8"))
P = json.loads((NS / "play/b_gcp_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_committed_files_are_what_the_builders_produce():
    assert S == bs.build() and T == bs.template(S) and P == gp.build() and DS == sd.build_bundle(sd.sample(), "sample-1")


def test_the_schedule_is_22_twelve_qubit_tasks_100_shots_256_qubits_and_14_60_usd():
    t = S["tasks"]
    assert len(t) == 22 and sum(x["shots"] for x in t) == 100 and [x["shots"] for x in t] == [5] * 12 + [4] * 10
    assert sum(x["qubits_counted"] for x in t) == 256 == 21 * 12 + 4 and t[-1]["qubits_counted"] == 4 and t[-1]["spare_qubits"] == 8 and all(x["spare_qubits"] == 0 for x in t[:-1])
    assert S["estimate_usd"] == 14.6 and S["suggested_max_usd_per_run"] == 18.25 and "not one connected 256-qubit circuit" in S["note"]
    assert all((NS / x["card_file"]).exists() and 0 <= x["card"] < 16 for x in t)


def _good():
    r = copy.deepcopy(T)
    for x in r["tasks"]:
        x["counts"] = {"000000000000": x["shots"] - 1, "111111111111": 1}
        x["elapsed_s"] = 1.5
    return r


def test_the_checker_accepts_a_consistent_result_and_finds_each_kind_of_fault():
    assert bs.check_results(S, _good()) == []
    assert any("no counts" in p for p in bs.check_results(S, T))                                   # the empty template is not a result
    r = _good(); r["tasks"][3]["counts"]["000000000000"] += 1
    assert bs.check_results(S, r) == ["task 3: counts add up to 6, scheduled 5"]
    r = _good(); r["tasks"][4]["shots"] = 9
    assert "task 4: shots 9, scheduled 5" in bs.check_results(S, r)
    r = _good(); r["tasks"][5]["counts"] = {"01": 5}
    assert any("12-bit" in p for p in bs.check_results(S, r))
    r = _good(); r["tasks"][6]["elapsed_s"] = -1
    assert any("elapsed_s" in p for p in bs.check_results(S, r))
    r = _good(); r["tasks"].pop()
    assert any("expected 22 tasks" in p for p in bs.check_results(S, r))
    r = _good(); r["tasks"][0]["index"] = 7
    assert "task 0: index mismatch" in bs.check_results(S, r)
    r = _good(); r["tasks"][1]["counts"] = {"000000000000": True}
    assert bs.check_results(S, r)
    assert bs.check_results(S, {"format": "x"}) == ["not a b-results/1 document"] and bs.check_results(S, "x") == ["not a b-results/1 document"]


def test_the_checker_cli(tmp_path):
    import subprocess, sys
    f = tmp_path / "r.json"
    f.write_text(json.dumps(_good()))
    a = subprocess.run([sys.executable, str(NS / "deck/b_schedule.py"), "check", str(f)], capture_output=True, text=True)
    assert a.returncode == 0 and "OK" in a.stdout
    f.write_text(json.dumps(T))
    b = subprocess.run([sys.executable, str(NS / "deck/b_schedule.py"), "check", str(f)], capture_output=True, text=True)
    assert b.returncode == 1 and "no counts" in b.stdout


def test_the_sample_bundle_verifies_and_tampering_is_caught():
    assert sd.verify_bundle(DS) == (True, "ok") and DS["manifest"]["signature"] is None and DS["manifest"]["count"] == 4
    assert {r["query"] for r in DS["records"]} == {"花", "蛇", "大人(カードゲーム)", "子供(ボードゲーム)"}
    b = copy.deepcopy(DS); b["records"][0]["snippet"] = "changed"
    assert sd.verify_bundle(b) == (False, "manifest does not match the records")
    b = copy.deepcopy(DS); b["records"].append(b["records"][0])
    assert sd.verify_bundle(b)[0] is False
    assert sd.verify_bundle({}) == (False, "malformed") and sd.verify_bundle({"format": "x"})[0] is False


def _rec(**over):
    r = {"query": "q", "source": "programmable-search-api", "title": "t", "url": "https://example.org/a", "snippet": "s", "retrieved_on": "2027-01-02", "note": ""}
    r.update(over)
    return r


@pytest.mark.parametrize("over,needle", [
    ({"source": "scraper"}, "source"), ({"source": "play-store"}, "source"), ({"url": "http://example.org"}, "url"), ({"url": "https://cdn.example.org/app.apk"}, "url"), ({"url": "data:text/html,x"}, "url"),
    ({"url": "https://play.google.com/store/apps/details?id=x"}, "url"), ({"url": "https://www.google.com/search?q=x"}, "url"), ({"url": None}, "must carry the url"),
    ({"snippet": "x" * 201}, "snippet"), ({"title": ""}, "title"), ({"query": "q" * 61}, "query"), ({"retrieved_on": "Jan 2"}, "retrieved_on"), ({"note": "n" * 201}, "note"),
    ({"source": "owner-curated"}, "owner-curated")])
def test_a_bad_record_is_refused(over, needle):
    assert any(needle in p for p in sd.validate_record(_rec(**over)))


def test_a_good_api_record_passes_and_extra_or_missing_fields_are_refused():
    assert sd.validate_record(_rec()) == [] and sd.validate_record(_rec(source="gemini-api-grounded")) == []
    assert "unknown field(s): apk_file" in sd.validate_record(dict(_rec(), apk_file="x"))[0] and "missing field(s): note" in sd.validate_record({k: v for k, v in _rec().items() if k != "note"})[0]
    assert sd.validate_record("x") == ["not a dict"] and sd.validate_dataset([]) and sd.validate_dataset([_rec()] * 501)
    with pytest.raises(ValueError):
        sd.build_bundle([_rec(url="http://x")], "v")


def test_the_plan_refuses_scraping_and_apks_is_owner_only_and_holds_no_secret():
    w = {x["asked"]: x for x in P["what_was_not_built"]}
    assert len(w) == 2 and all("against" in x["why_not"] or "cannot run on iOS" in x["why_not"] for x in w.values())
    txt = json.dumps(P, ensure_ascii=False)
    for need in ("Programmable Search", "Gemini API with grounding", "Secret Manager", "iOS receives DATA", "iOS receives data, never programs", "no scraping"):
        assert need in txt
    assert "Claude has no access to Google Cloud, Cloudflare, Apollo, AWS or Apple" in P["note"] and "Service facts are unverified" in P["note"]
    assert P["statuses"]["gcp_project"].endswith("owner only") and P["statuses"]["aws_run"].endswith("owner only") and P["statuses"]["signing"].endswith("holder only")
    assert "no token is ever written here" in P["cloudflare_domains"]["who"] and P["cloudflare_domains"]["domains"] == ["cure-api.com", "sig2.online"]
    assert "PUBLIC key" in P["cloudflare_domains"]["suggested_roles"]["sig2.online"] and "no private key" in P["cloudflare_domains"]["suggested_roles"]["sig2.online"]
    assert "sonnet-browser" in P["google_cloud_project_sonnet_browser"]["steps"][0] and "unverified" in P["apollo_server"]["status"]
    assert "Nothing here shows, ranks or recommends securities or prices" in P["readings"]["market_sphere_22"]
    for pat in ("AKIA", "aws_secret", "@gmail", "@icloud", "BEGIN ", "sk-", "AIza"):
        assert pat not in txt


def test_the_paper_records_the_b_plan_and_what_was_not_built():
    for need in ("b_gcp_plan.json", "b_schedule.py", "search_dataset.py", "約 14.6 ドル", "スクレイピング", "iOS には、プログラムではなくデータ", "sig2.online"):
        assert need in PAPER
