import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("fabrica_plan", NS / "deck/fabrica_plan.py")
fp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fp)
P = fp.load()
TAX = json.loads((NS / "llm_taxonomy.json").read_text(encoding="utf-8"))


def test_the_plan_is_valid_provisional_and_links_to_the_taxonomy():
    assert fp.check(P, TAX) is True
    assert [x["status"] for x in P["platforms"]] == ["計画中"] * 4 and all(f["status"] == "仮" for f in P["figures"])
    assert P["points"]["withdrawable"] is False and P["gems"]["gemGreen"]["departments"] == ["study-labs-forms"]


def test_no_address_money_claim_or_personal_data_appears_anywhere():
    blob = json.dumps(P, ensure_ascii=False)
    assert "@" not in blob and "Updoll" not in blob and "Cure-API" not in blob
    assert all(x.startswith("{") and x.endswith("}") for v in P["mail"]["slots"].values() for x in v)
    assert P["layers"]["stages"]["asks_age"] is False and P["layers"]["content"]["real_persons_data"] is False


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["figures"][0].update(status="確定"), "provisional"), (lambda p: p["platforms"][3].update(status="公開中"), "banned|planned"), (lambda p: p["points"].update(withdrawable=True), "withdrawn"),
    (lambda p: p["mail"]["slots"]["gemRed"].append("a" + chr(64) + "b.example"), "address"), (lambda p: p["mail"]["slots"]["gemRed"].__setitem__(0, "red"), "empty slots"),
    (lambda p: p["layers"]["stages"].update(asks_age=True), "self-chosen"), (lambda p: p["layers"]["stages"].update(collects_personal_data=True), "self-chosen"),
    (lambda p: p["layers"]["app"].update(all_ages=False), "all-ages"), (lambda p: p["layers"]["app"]["characters"]["heroines"].update(age="minor"), "all-ages"),
    (lambda p: p["layers"]["app"]["characters"]["boy"].update(can_decline=False), "boy"), (lambda p: p["layers"]["app"]["scenes"].remove("休む場面"), "boy"),
    (lambda p: p["layers"]["operations"].update(touches_real_servers=True), "simulation"), (lambda p: p["layers"]["content"].update(real_persons_data=True), "fictional"),
    (lambda p: p["gems"]["gemGreen"].update(departments=["study-labs-forms", "cloud-flare-nurse-station"]), "study-labs-forms only"),
    (lambda p: p["layers"]["content"].update(what="出金用のクレジット"), "banned"), (lambda p: p["layers"]["content"].update(what="市場は500万人"), "unit"),
    (lambda p: p.update(note="plan"), "must state"), (lambda p: p["mail"]["rules"].remove("mail carries no commands"), "mail rules"),
])
def test_the_checker_rejects_unsafe_plans(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises(fp.FabricaError, match=needle):
        fp.check(p, TAX)
