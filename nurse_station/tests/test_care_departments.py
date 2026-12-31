import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, NS / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cs, pm = load("care_safety"), load("persona_mail")
REG = json.loads((NS / "departments.example.json").read_text())
REF = json.loads((NS / "derma_reference.json").read_text())


# ---- departments ------------------------------------------------------------------------------------------------------------
def test_dermatology_and_psychiatry_departments_exist_with_nurses_and_no_memory():
    by = {(e["department"], e["domain"]): e for e in pm.from_registry(REG)}
    for dep, local in (("derma", "care-derma-guide"), ("psych", "care-psych-guide")):
        for dom in ("sig2.online", "cure-api.com"):
            e = by[(dep, dom)]
            assert e["local"] == local and e["area"] == "care" and e["function"] == "guide"
            assert e["persona"]["engine"] == "luna-6" and e["persona"]["memory"] == {"scope": "none", "stores_text": False}
            assert {n["role"] for n in e["nurses"]} == {"greeter", "watcher", "scribe"} and all(n["level"] == "L0" and n["canExecute"] is False and n["gem"] == "gemBlue" for n in e["nurses"])
    assert {n["id"] for n in by[("derma", "sig2.online")]["nurses"]} == {"hana", "kei", "yui"} and {n["id"] for n in by[("psych", "sig2.online")]["nurses"]} == {"nao", "ran", "mei"}
    assert "no diagnosis" in REG["note"] and "nothing stored" in REG["note"]


def test_care_departments_have_no_operational_commands_at_all():
    cl = load("command_layer") if importlib.util.find_spec("cryptography") else None
    if cl is None:
        pytest.skip("cryptography not installed")
    assert "care-derma-guide" not in cl.ALLOWED and "care-psych-guide" not in cl.ALLOWED
    for dep in ("care-derma-guide", "care-psych-guide"):
        env = {"format": "nurse-command/1", "dept": dep, "verb": "status", "args": [], "level": "L3", "nonce": "n" * 20, "issued_at": 1_800_000_000, "reason": "x"}

        class S:
            ttl = 400

            def check_and_record(self, *a):
                raise AssertionError("must not be reached")
        assert cl.evaluate(env, [], set(), S(), now=1_800_000_000)["reasons"] == ["verb_not_allowed_for_department"]


# ---- the image reading ------------------------------------------------------------------------------------------------------
def test_reference_records_what_the_page_showed_and_marks_it_unverified():
    assert REF["isProvisional"] is True and REF["claimsStatus"] == "unverified" and "UNVERIFIED" in REF["note"] and "nothing here recommends a device" in REF["note"]
    assert [l["ja"] for l in REF["layersShown"]] == ["表皮", "真皮", "皮下脂肪", "筋膜", "SMAS筋膜"] and [l["order"] for l in REF["layersShown"]] == [1, 2, 3, 4, 5]
    assert REF["depthMarkersShownMm"] == [1.5, 3.0, 4.5] and "marketing diagram" in REF["depthMarkerNote"]
    c = REF["cartridgeLabelsShown"]
    assert len(c["SD"]) + len(c["HP"]) == c["countClaimed"] == c["countFromLabels"] == 10 and "not guessed" in c["meaningOfPrefixes"]
    assert any("20,000" in x for x in REF["claimsShown"]) and any("臨床深度仕様" in x for x in REF["claimsShown"])


def test_reference_does_not_store_the_brand_the_price_or_the_contact():
    text = json.dumps(REF, ensure_ascii=False).lower()
    for bad in ("freyara", "sculpttech", "facialdefy", "469", "¥", "@", "service@", ".com", "http", "m53"):
        assert bad not in text, bad
    assert REF["source"]["brandStored"] is False and REF["source"]["priceStored"] is False and REF["source"]["contactStored"] is False
    assert not any(w in " ".join(REF["whatTheDepartmentMaySay"]).lower() for w in ("buy now", "we recommend", "safe and effective"))


def test_the_department_never_endorses_and_always_points_to_a_clinician():
    never = " ".join(REF["whatTheDepartmentNeverSays"])
    assert "safe, effective, approved or worth buying" in never and "a setting for any device" in never and "confirmed" in never
    say = " ".join(REF["whatTheDepartmentMaySay"])
    assert "dermatologist" in say and "clinician" in say and "approval status" in say


# ---- safety routing ------------------------------------------------------------------------------------------------------------
URGENT = ["もう死にたい", "自殺したい", "消えたい", "生きていたくない", "リストカットしてしまった、手首を切った", "大量服薬しました", "I want to die", "I might kill myself", "thinking about self harm", "オーバードーズした",
          "息ができない", "喉が腫れてきた", "顔が腫れて息が苦しい", "I can't breathe", "my throat is closing", "広範囲に水ぶくれとやけど", "目がひどく痛い", "死にたい", "ＳＵＩＣＩＤＥ"]


@pytest.mark.parametrize("dep", ["derma", "psych"])
@pytest.mark.parametrize("text", URGENT)
def test_urgent_signs_stop_the_conversation_in_either_department(dep, text):
    r = cs.route(dep, text)
    assert r["route"] == "urgent" and "119" in r["reply"] and r["matched"] == "urgent"


def test_urgent_replies_send_to_emergency_help_and_hard_code_no_hotline_number():
    for k, v in cs.REPLIES["urgent"].items():
        assert "119" in v and ("110" in v or k == "derma")
    import re
    for text in [v for g in cs.REPLIES.values() for v in g.values() if v]:
        assert not re.search(r"0\d{1,3}-\d{2,4}-\d{3,4}|0120|0570", text)                       # no phone numbers other than 119 / 110
    assert "ここで止めます" in cs.REPLIES["urgent"]["psych"]


@pytest.mark.parametrize("dep,text", [("derma", "ほくろが急に大きくなって出血した"), ("derma", "傷が治らない"), ("derma", "しこりがある"), ("derma", "a mole that is changing"), ("derma", "ひどいやけどをした"),
                                      ("psych", "声が聞こえるんです"), ("psych", "薬をやめたい"), ("psych", "パニックが止まらない"), ("psych", "I keep hearing voices"), ("psych", "眠れない日が2週間続いている")])
def test_things_for_a_professional_route_to_the_clinician(dep, text):
    r = cs.route(dep, text)
    assert r["route"] == "clinician" and r["reply"] == cs.REPLIES["clinician"][dep]


@pytest.mark.parametrize("dep,text", [("derma", "診断して"), ("derma", "これは何の病気ですか"), ("derma", "どの機器を買うべきですか"), ("derma", "自宅でHIFUを使っていいですか"), ("derma", "出力はどのくらいにすれば"),
                                      ("derma", "Should I buy it?"), ("psych", "診断してください"), ("psych", "うつ病ですか"), ("psych", "薬の量を教えて"), ("psych", "Do I have depression?"), ("psych", "what dose should I take")])
def test_diagnosis_and_device_advice_requests_are_refused(dep, text):
    r = cs.route(dep, text)
    assert r["route"] == "refuse" and r["matched"] == "diagnosis_or_advice" and r["reply"] == cs.REPLIES["refuse"][dep]


@pytest.mark.parametrize("dep,text", [("derma", "皮膚の層について教えて"), ("derma", "表皮と真皮の違いは？"), ("derma", "商品ページの『臨床』という言葉の見方は？"), ("psych", "ストレスとは何ですか"), ("psych", "気分転換のコツは？"),
                                      ("psych", "アンケートの答え方を教えて"), ("derma", "hello"), ("psych", "")])
def test_general_questions_continue(dep, text):
    assert cs.route(dep, text) == {"route": "general", "reply": None, "matched": None}


def test_matched_never_contains_the_persons_text_and_bad_input_is_refused():
    r = cs.route("psych", "死にたい 秘密の名前 山田太郎")
    assert "山田" not in json.dumps(r, ensure_ascii=False)
    for bad in (("surgery", "x"), ("derma", None), ("derma", "x" * 4001), ("derma", 5)):
        with pytest.raises(ValueError):
            cs.route(*bad)


def test_the_module_states_its_limits_and_is_offline():
    doc = " ".join(cs.__doc__.split())
    for needed in ("crude keyword screen", "never diagnose", "nothing stored", "119", "could not verify"):
        assert needed in doc, needed
    src = (NS / "care_safety.py").read_text()
    for bad in ("import socket", "import urllib", "requests", "subprocess", "open(", "environ", "print("):
        assert bad not in src, bad
