import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("pricing_sheet", NS / "deck/pricing_sheet.py")
ps = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ps)
D = json.loads((NS / "play/pricing_estimate.json").read_text(encoding="utf-8"))


def test_the_json_is_current_provisional_and_states_what_is_reported_and_what_is_assumed():
    assert D == ps.build_spec() and D["isProvisional"] is True
    for need in ("Arithmetic only", "all provisional", "not advice", "unopened AI overview", "assumptions", "general knowledge, not verified", "No payment is taken", "third-party work"):
        assert need in D["note"]
    assert D["sources"]["wig_prices"].startswith("reported") and "links not opened" in D["sources"]["wig_prices"] and "third-party" in D["rights_flag"]
    blob = json.dumps(D, ensure_ascii=False)
    for bad in ("https://", "beautygarage", "rakuten", "今すぐ", "期間限定", "残りわずか", "必ず売れ", "確実に儲", "保証します", "@"):
        assert bad not in blob


def test_cost_plus_arithmetic_by_hand():
    r = ps.wig_row("FB-606", "卸", 5445)
    assert r["base_ex_tax"] == 4950.0 and r["cost_ex_tax"] == 4950 + 1500 + 3 * 1200 == 10050.0 and r["cost_with_overhead"] == 11055.0
    assert r["price_at_target_ex_tax"] == round(11055 / 0.7, 2) and r["price_at_target_incl_tax"] == round(11055 / 0.7 * 1.1, 2) == 17372.14
    assert r["margin_at_mother_price"] == round((12000 / 1.1 - 11055) / (12000 / 1.1), 4) == -0.0134


def test_what_the_12000_yen_price_can_cover_for_the_cheapest_base_wig():
    t, m, oh, base = 0.10, 0.30, 0.10, 4950
    budget = 12000 / (1 + t) * (1 - m) / (1 + oh)
    assert round(budget - base) == 1992                                                                                  # materials plus labour may use only about 2,000 yen
    assert all(w["margin_at_mother_price"] < 0 for w in D["wigs"])                                                  # with 1,500 yen of materials and 3 hours, no listed base wig reaches break-even at 12,000 yen


def test_app_rows_fall_as_units_rise_and_a_lower_store_fee_lowers_the_price():
    rows, small = D["app_rows"], D["app_rows_small_business"]
    assert [r["units"] for r in rows] == [50, 200, 1000] and all(r["total_cost"] == 240000 for r in rows)
    assert rows[0]["price_incl_tax"] > rows[1]["price_incl_tax"] > rows[2]["price_incl_tax"] and all(s["price_incl_tax"] < r["price_incl_tax"] for s, r in zip(small, rows))
    assert rows[1]["price_incl_tax"] == round(240000 / 200 / 0.7 / 0.7 * 1.1, 2) == 2693.88


def test_the_owners_price_of_1500_yen_and_its_break_even_units():
    a = D["app_at_owner_price"]
    import math
    net = 1500 / 1.1 * 0.7
    assert a["standard_fee"]["net_per_unit"] == round(net, 2) == 954.55 and a["standard_fee"]["breakeven_units"] == math.ceil(240000 / net) == 252 and a["standard_fee"]["target_margin_units"] == math.ceil(240000 / (net * 0.7)) == 360
    net2 = 1500 / 1.1 * 0.85
    assert a["small_business_fee_reported"]["breakeven_units"] == math.ceil(240000 / net2) == 208 and a["small_business_fee_reported"]["target_margin_units"] == 296
    assert D["app_inputs"]["price_incl_tax"] == 1500 and D["inputs"]["materials_yen"] == 1500 and D["inputs"]["labour_hours"] == 3


def test_the_spreadsheet_keeps_live_formulas_and_agrees_with_the_python_after_recalculation():
    openpyxl = pytest.importorskip("openpyxl")
    path = NS / "play/pricing_estimate.xlsx"
    f = openpyxl.load_workbook(path)
    v = openpyxl.load_workbook(path, data_only=True)
    assert f.sheetnames == ["入力", "ウィッグの原価", "アプリの価格"]
    n = sum(1 for ws in f for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    assert n == 66
    w, wv = f["ウィッグの原価"], v["ウィッグの原価"]
    for r, row in zip(range(2, 9), D["wigs"]):
        assert isinstance(w.cell(r, 8).value, str) and w.cell(r, 8).value.startswith("=")                               # an output is a formula, not a pasted number
        assert abs(wv.cell(r, 8).value - row["price_at_target_incl_tax"]) < 0.01 and abs(wv.cell(r, 9).value - row["margin_at_mother_price"]) < 1e-3
    s, sv = f["アプリの価格"], v["アプリの価格"]
    for r, row in zip(range(12, 15), D["app_rows"]):
        assert s.cell(r, 6).value.startswith("=") and abs(sv.cell(r, 6).value - row["price_incl_tax"]) < 0.01
    assert [sv.cell(r, 2).value for r in (16, 20, 21)] == [1500, 252, 360] and [sv.cell(r, 3).value for r in (20, 21)] == [208, 296]
    assert "仮" in f["入力"]["A1"].value and not any(isinstance(c.value, str) and "http" in c.value for ws in f for row in ws.iter_rows() for c in row)
