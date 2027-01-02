import datetime
import importlib.util
import json
import pathlib
import random
import re
import threading
import urllib.error
import urllib.request

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


vt, srvmod, ep = _load("deck/vote_tally.py"), _load("deck/vote_local_server.py"), _load("deck/era_play.py")
DESIGN = json.loads((NS / "play/voting_design.json").read_text(encoding="utf-8"))
NOW = datetime.datetime(2027, 1, 2, 12, 0, 0)                 # a Saturday: ISO week 2026-W53
PER = vt.period_of(NOW.date())


def body(**over):
    b = {"ballot": "music_top3", "period": PER, "decade": "1990年代", "genres": ["ロック", "ジャズ", "ポップス"]}
    b.update(over)
    return json.dumps(b, ensure_ascii=False).encode("utf-8")


def service(verifier=None, master=b"m" * 32, **kw):
    return vt.VoteService(vt.Tally(**kw), vt.Dedupe(master), verifier or vt.DevVerifier(), vt.RateLimiter())


def post(svc, key, raw, now=NOW, caller="c"):
    return svc.handle("POST", "/v1/ballots", raw, {"x-attestation": "dev:" + key} if key else {}, caller, now)


# ---------- periods ----------
def test_period_arithmetic_and_the_week_53_boundary():
    assert vt.period_of(datetime.date(2027, 1, 2)) == "2026-W53" and vt.period_of(datetime.date(2027, 1, 3)) == "2026-W53" and vt.period_of(datetime.date(2027, 1, 4)) == "2027-W01"
    assert vt.period_end("2026-W53") == datetime.date(2027, 1, 3) and vt.period_end("2027-W01") == datetime.date(2027, 1, 10)
    for bad in ("2027-W53", "2027-W00", "2027-W54", "2027W01", "27-W01", "2027-w01", "", "2027-W1", "2027-W01\n", " 2027-W01"):
        with pytest.raises(ValueError):
            vt.period_end(bad)


# ---------- validation ----------
@pytest.mark.parametrize("raw,code", [
    (b"x" * 1025, "too_large"), (b"not json", "bad_json"), (b"\xff\xfe", "bad_json"), (b"[]", "bad_shape"), (b"{}", "bad_shape"),
    (json.dumps({"ballot": "music_top3", "period": PER, "decade": "1990年代", "genres": ["ロック"], "email": "x"}).encode(), "bad_shape"),
    (body(ballot="manga_top3"), "bad_ballot"), (body(period="2027-W53"), "bad_period"), (body(period=5), "bad_period"), (body(decade="1990"), "bad_decade"), (body(decade=None), "bad_decade"),
    (body(genres=[]), "bad_genres"), (body(genres=["ロック"] * 2), "bad_genres"), (body(genres=["ロック", "ジャズ", "ポップス", "クラシック"]), "bad_genres"), (body(genres=["存在しない"]), "bad_genres"), (body(genres="ロック"), "bad_genres"), (body(genres=[1]), "bad_genres")])
def test_bad_ballots_are_refused_with_a_code(raw, code):
    ok, c, b = vt.validate_ballot(raw)
    assert (ok, c, b) == (False, code, None)


def test_good_ballots_are_accepted_with_one_to_three_genres():
    for g in (["ロック"], ["ロック", "ジャズ"], ["ロック", "ジャズ", "ポップス"]):
        ok, c, b = vt.validate_ballot(body(genres=g))
        assert ok and c == "ok" and b["genres"] == g and set(b) == {"ballot", "period", "decade", "genres"}
    assert vt.validate_ballot(body().ljust(1024))[0] is True and vt.validate_ballot(body().ljust(1025))[0] is False          # the limit is exactly 1024 bytes
    assert len(vt.GENRES) == 12 and len(vt.DECADES) == 7 and vt.GENRES == ep.GENRES and vt.DECADES == ep.DECADES


# ---------- the tally against an independent calculation ----------
def independent(ballots):
    """Borda 3-2-1 with the design's tie rules, written again from the design text (per decade)."""
    sc, fi = {}, {}
    for r in ballots:
        for w, g in zip((3, 2, 1), r):
            sc[g] = sc.get(g, 0) + w
        fi[r[0]] = fi.get(r[0], 0) + 1
    return sorted(sc, key=lambda g: (-sc[g], -fi.get(g, 0), vt.GENRES.index(g)))[:3], sc


def test_the_worked_example_of_the_design_is_reproduced_by_the_code():
    t = vt.Tally()
    for n, r in [(b["voters"], b["ranking"]) for b in DESIGN["worked_example"]["ballots"]]:
        for _ in range(n):
            t.add({"ballot": "music_top3", "period": PER, "decade": "1990年代", "genres": r})
    assert t.cells[(PER, "1990年代")]["scores"] == DESIGN["worked_example"]["scores"] == {"ロック": 53, "ポップス": 48, "ジャズ": 41, "クラシック": 8}
    doc = t.publish(PER)
    row = [d for d in doc["decades"] if d["decade"] == "1990年代"][0]
    assert row == {"decade": "1990年代", "published": True, "top3": ["ロック", "ポップス", "ジャズ"], "voters": "20以上"}


def test_random_ballots_agree_with_the_independent_calculation_and_the_minimum_is_respected():
    rnd = random.Random(2027)
    t = vt.Tally()
    by = {d: [] for d in vt.DECADES}
    for _ in range(900):
        d = rnd.choice(vt.DECADES)
        r = rnd.sample(vt.GENRES, rnd.randint(1, 3))
        by[d].append(r)
        t.add({"ballot": "music_top3", "period": PER, "decade": d, "genres": r})
    doc = t.publish(PER)
    for row in doc["decades"]:
        rs = by[row["decade"]]
        assert row["published"] == (len(rs) >= 20)
        top, sc = independent(rs)
        assert t.cells[(PER, row["decade"])]["scores"] == sc and t.cells[(PER, row["decade"])]["voters"] == len(rs)
        if row["published"]:
            assert row["top3"] == top


def test_minimum_voters_exactly_19_withheld_20_published_and_no_numbers_leak():
    for n, pub in ((19, False), (20, True)):
        t = vt.Tally()
        for i in range(n):
            t.add({"ballot": "music_top3", "period": PER, "decade": "2000年代", "genres": ["ジャズ", "ロック"]})
        row = [d for d in t.publish(PER)["decades"] if d["decade"] == "2000年代"][0]
        assert row["published"] is pub
        if pub:
            assert set(row) == {"decade", "published", "top3", "voters"} and row["voters"] == "20以上"
        else:
            assert row == {"decade": "2000年代", "published": False}                                # nothing about the count of a withheld cell
    doc = vt.Tally().publish(PER)
    assert all(d == {"decade": d["decade"], "published": False} for d in doc["decades"]) and len(doc["decades"]) == 7
    txt = json.dumps(doc, ensure_ascii=False)
    assert "score" not in txt and "count" not in txt and doc["wording"] == "このアプリの投票者の結果です。世の中全体の人気ではありません。" == DESIGN["publication"]["required_wording"]


def test_tie_breaks_first_places_then_the_order_of_the_genre_list():
    t = vt.Tally(k_min=1)
    # A: 3+1 = 4 with one first place; B: 2+2 = 4 with no first place -> A wins on first places
    for r in (["ロック", "ジャズ"], ["ポップス", "ジャズ", "ロック"]):
        t.add({"ballot": "music_top3", "period": PER, "decade": "1980年代", "genres": r})
    assert t.cells[(PER, "1980年代")]["scores"] == {"ロック": 4, "ジャズ": 4, "ポップス": 3}
    assert t.ranking(PER, "1980年代")[:2] == ["ロック", "ジャズ"]                                   # ロック has 1 first place, ジャズ none
    t2 = vt.Tally(k_min=1)
    t2.add({"ballot": "music_top3", "period": PER, "decade": "1980年代", "genres": ["ジャズ"]})
    t2.add({"ballot": "music_top3", "period": PER, "decade": "1980年代", "genres": ["ロック"]})
    assert t2.ranking(PER, "1980年代") == ["ロック", "ジャズ"]                                       # equal score and first places: list order (ロック before ジャズ)
    assert vt.GENRES.index("ロック") < vt.GENRES.index("ジャズ")


# ---------- de-duplication ----------
def test_one_vote_per_instance_per_period_and_the_token_is_one_way():
    d = vt.Dedupe(b"s" * 32)
    assert d.first_time("abc", PER) is True and d.first_time("abc", PER) is False and d.first_time("abd", PER) is True and d.first_time("abc", "2027-W01") is True
    t = d.token("abc", PER)
    assert re.fullmatch(r"[0-9a-f]{64}", t) and "abc" not in t and t != d.token("abc", "2027-W01") and t != vt.Dedupe(b"t" * 32).token("abc", PER)
    assert all("abc" not in x for s in d.seen.values() for x in s)
    with pytest.raises(ValueError):
        vt.Dedupe(b"short")


def test_tokens_are_purged_seven_days_after_the_period_ends_and_not_before():
    d = vt.Dedupe(b"s" * 32)
    d.first_time("k", "2026-W53")
    end = vt.period_end("2026-W53")
    assert d.purge(end + datetime.timedelta(days=7)) == [] and "2026-W53" in d.seen                 # the 7th day after: kept
    assert d.purge(end + datetime.timedelta(days=8)) == ["2026-W53"] and d.seen == {}


def test_housekeeping_drops_old_counts_and_tokens():
    svc = service(k_min=1)
    post(svc, "a", body())
    later = datetime.date(2027, 2, 1)
    gone = svc.housekeeping(later)
    assert gone == [PER] and svc.tally.cells == {}


# ---------- rate limit, verifier ----------
def test_rate_limit_allows_ten_per_minute_then_429_and_resets_and_holds_only_hashes():
    r = vt.RateLimiter()
    assert [r.allow("who", 1000.0) for _ in range(11)] == [True] * 10 + [False] and r.allow("other", 1000.0) is True
    assert r.allow("who", 1059.0) is False and r.allow("who", 1060.0) is True
    assert all("who" not in k and len(k) == 16 for k in r.buckets)


def test_the_default_verifier_refuses_everything_and_the_dev_verifier_is_strict():
    svc = service(verifier=vt.RefusingVerifier())
    assert post(svc, "abc", body())[0] == 403 and svc.tally.cells == {}
    v = vt.DevVerifier()
    assert v.verify("dev:abc_-1") == "abc_-1" and all(v.verify(x) is None for x in (None, "", "abc", "dev:", "dev:a b", "dev:" + "a" * 65, "DEV:abc", "dev:abc\n"))


# ---------- the request handler ----------
def test_statuses_of_every_path():
    svc = service()
    svc.limiter = vt.RateLimiter(limit=10 ** 6)                                                        # this test makes many calls from one caller
    assert post(svc, "a", body()) == (202, {"accepted": True, "period": PER})
    assert post(svc, "a", body()) == (409, {"error": "already_voted"})
    assert post(svc, None, body())[0] == 403 and post(svc, "b", b"nope")[0] == 400 and post(svc, "b", b"x" * 2000)[0] == 400
    assert post(svc, "b", body(period="2027-W01"))[1] == {"error": "bad_period"} and post(svc, "b", body(period="2026-W52"))[1] == {"error": "bad_period"}       # only the current week
    assert svc.handle("GET", "/v1/ballots", b"", {}, "c", NOW)[0] == 405 and svc.handle("POST", "/v1/results/%s.json" % PER, b"", {}, "c", NOW)[0] == 405
    assert svc.handle("GET", "/nope", b"", {}, "c", NOW)[0] == 404 and svc.handle("GET", "/v1/results/2027-W53.json", b"", {}, "c", NOW)[0] == 404 and svc.handle("GET", "/v1/results/x.json", b"", {}, "c", NOW)[0] == 404
    s, doc = svc.handle("GET", "/v1/results/%s.json" % PER, b"", {}, "c", NOW)
    assert s == 200 and doc["format"] == "vote-results/1" and all(not d["published"] for d in doc["decades"])                # one voter: nothing is published


def test_a_full_week_through_the_handler_publishes_only_cells_with_enough_voters():
    svc = service()
    svc.limiter = vt.RateLimiter(limit=10 ** 6)
    for i in range(20):
        assert post(svc, "v%d" % i, body(decade="1970年代", genres=["フォーク", "ロック"]), caller="c%d" % i)[0] == 202
    for i in range(5):
        assert post(svc, "w%d" % i, body(decade="2010年代", genres=["ヒップホップ"]), caller="d%d" % i)[0] == 202
    doc = svc.handle("GET", "/v1/results/%s.json" % PER, b"", {}, "c", NOW)[1]
    rows = {d["decade"]: d for d in doc["decades"]}
    assert rows["1970年代"] == {"decade": "1970年代", "published": True, "top3": ["フォーク", "ロック"], "voters": "20以上"} and rows["2010年代"] == {"decade": "2010年代", "published": False}


def test_responses_never_contain_the_attestation_or_the_key():
    svc = service()
    for r in (post(svc, "secretkey123", body()), post(svc, "secretkey123", body()), post(svc, "secretkey123", b"bad")):
        assert "secretkey123" not in json.dumps(r[1]) and "dev:" not in json.dumps(r[1])
    assert all("secretkey123" not in json.dumps(v, default=sorted) for v in svc.tally.cells.values())


def test_rate_limit_applies_before_anything_else():
    svc = service()
    codes = [post(svc, "k%d" % i, body(), caller="same")[0] for i in range(12)]
    assert codes == [202] * 10 + [429, 429]                                                                 # ten pass (each a different instance), then 429


def test_export_results_writes_the_public_document_for_signing(tmp_path):
    t = vt.Tally(k_min=1)
    t.add({"ballot": "music_top3", "period": PER, "decade": "1990年代", "genres": ["ロック"]})
    vt.export_results(t, PER, tmp_path / "r.json")
    d = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert d["period"] == PER and d["wording"] == vt.WORDING and "signature" not in json.dumps(d)          # unsigned: the holder signs it


# ---------- the loopback server, for real ----------
@pytest.fixture()
def server():
    srv, svc = srvmod.serve(0)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield srv, svc
    srv.shutdown()
    srv.server_close()


def call(srv, method, path, data=None, headers=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path), data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8")), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8")), dict(e.headers)


def test_the_local_server_round_trip_on_the_loopback():
    srv, svc = srvmod.serve(0)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        assert srv.server_address[0] == "127.0.0.1"
        now = datetime.datetime.now()
        good = json.dumps({"ballot": "music_top3", "period": vt.period_of(now.date()), "decade": "1990年代", "genres": ["ロック", "ジャズ"]}, ensure_ascii=False).encode()
        h = {"Content-Type": "application/json", "x-attestation": "dev:abc"}
        s, b, hd = call(srv, "POST", "/v1/ballots", good, h)
        assert s == 202 and b["accepted"] is True and hd["Cache-Control"] == "no-store"
        assert call(srv, "POST", "/v1/ballots", good, h)[0] == 409
        assert call(srv, "POST", "/v1/ballots", good, {"Content-Type": "application/json"})[0] == 403
        assert call(srv, "POST", "/v1/ballots", b"x" * 2000, h)[0] == 400
        s, doc, _ = call(srv, "GET", "/v1/results/%s.json" % vt.period_of(now.date()))
        assert s == 200 and doc["format"] == "vote-results/1" and all(not d["published"] for d in doc["decades"])
        assert call(srv, "GET", "/nothing")[0] == 404
        assert svc.tally.cells[(vt.period_of(now.date()), "1990年代")]["voters"] == 1
        s, b, _ = call(srv, "GET", "/v1/results/%s.json" % vt.period_of(now.date()), headers={"Host": "example.org"})
        assert s == 403 and b == {"error": "loopback_only"}
    finally:
        srv.shutdown()
        srv.server_close()


# ---------- what the code must not do ----------
def test_source_hygiene_no_network_clients_no_caller_logging_no_persistence():
    for name in ("vote_tally.py", "vote_local_server.py"):
        src = (NS / "deck" / name).read_text(encoding="utf-8")
        assert not re.search(r"urllib|requests|socket\.|smtplib|subprocess|os\.system|eval\(|exec\(|pickle|sqlite|shelve|import logging|logging\.", src), name
    tally_src = (NS / "deck/vote_tally.py").read_text(encoding="utf-8")
    assert "print(" not in tally_src
    assert tally_src.count("open(") == 0 and tally_src.count("write_text") == 1                                  # the only file written is the exported public result
    server_src = (NS / "deck/vote_local_server.py").read_text(encoding="utf-8")
    assert re.findall(r"print\((.*)\)", server_src) == ['"listening on http://127.0.0.1:%d (loopback only, in memory, dev verifier)" % srv.server_address[1]']          # the only output: one start-up line
    assert "client_address" not in server_src and "X-Forwarded" not in server_src and 'ThreadingHTTPServer(("127.0.0.1"' in server_src and "def log_message" in server_src
    assert not re.search(r"AKIA|@gmail|@icloud|BEGIN |sk-|AIza|token\s*=", tally_src + server_src)
    assert "NOT implemented here, on purpose" in tally_src and "class RefusingVerifier" in tally_src


def test_constants_match_the_design_record():
    assert vt.K_MIN == DESIGN["scoring"]["minimum_voters_to_publish"] and list(vt.WEIGHTS) == DESIGN["scoring"]["weights"] and vt.MAX_BODY == DESIGN["api"]["post"]["max_body_bytes"] and vt.PURGE_DAYS_AFTER_PERIOD == DESIGN["dedupe"]["kept_until_days_after_period_end"]
    assert vt.WORDING == DESIGN["publication"]["required_wording"] and vt.BALLOT_ID == DESIGN["ballot"]["id"]
