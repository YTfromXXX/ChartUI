#!/usr/bin/env python3
"""A provisional pricing estimate, as a spreadsheet with live formulas (play/pricing_estimate.xlsx) and a JSON mirror (play/pricing_estimate.json).
Sheet 1: what a wig like the one in the owner's photo would have to sell for, from a cost-plus calculation whose base-wig prices are REPORTED (an unopened AI overview of a maker's price list) and whose other inputs are ASSUMPTIONS to be replaced by the owner's real numbers.
Sheet 2: what a standalone Sonnet Browser app (memory card plus developer tool) would have to sell for to cover its cost, with an assumed store fee.
Everything is provisional. No payment is taken anywhere; this is arithmetic, not advice. The Python functions below are the reference; the spreadsheet's formulas must agree with them (checked after a LibreOffice recalculation).

  python deck/pricing_sheet.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
INPUTS = {"tax_rate": 0.10, "materials_yen": 1500, "labour_hours": 3, "hourly_yen": 1200, "overhead_rate": 0.10, "target_margin": 0.30, "mother_salon_price_incl_tax": 12000}
# REPORTED (an unopened AI overview; not verified): base training wigs of one maker, tax-included yen. The wholesale price where one was given, else the low end of the retail range.
WIGS = [("FB-606(基礎カット)", "卸", 5445), ("AR-3000EB(レディースベーシック)", "通販(下限)", 6490), ("MC-004 VER.2(メンズベーシック)", "卸", 6380), ("EX-7(毛量バランス)", "卸", 8250),
        ("337S(カット上位)", "通販(下限)", 13420), ("R-008(理容師実技試験系)", "卸", 17930), ("906DE2(美容師実技デザイン巻き系)", "卸", 31515)]
APP = {"price_incl_tax": 1500, "dev_hours": 80, "dev_hourly_yen": 3000, "server_monthly_yen": 0, "months": 12, "store_fee": 0.30, "store_fee_small_business_reported": 0.15, "units": [50, 200, 1000]}


def wig_row(name, kind, incl, inp=INPUTS):
    t = inp["tax_rate"]
    ex = incl / (1 + t)
    cost = ex + inp["materials_yen"] + inp["labour_hours"] * inp["hourly_yen"]
    cost_oh = cost * (1 + inp["overhead_rate"])
    price_ex = cost_oh / (1 - inp["target_margin"])
    mother_ex = inp["mother_salon_price_incl_tax"] / (1 + t)
    return {"model": name, "kind": kind, "base_incl_tax": incl, "base_ex_tax": round(ex, 2), "cost_ex_tax": round(cost, 2), "cost_with_overhead": round(cost_oh, 2), "price_at_target_ex_tax": round(price_ex, 2),
            "price_at_target_incl_tax": round(price_ex * (1 + t), 2), "margin_at_mother_price": round((mother_ex - cost_oh) / mother_ex, 4)}


def app_row(units, inp=INPUTS, app=APP, fee=None):
    fee = app["store_fee"] if fee is None else fee
    total = app["dev_hours"] * app["dev_hourly_yen"] + app["server_monthly_yen"] * app["months"]
    per_unit = total / units
    net_needed = per_unit / (1 - inp["target_margin"])
    before_fee = net_needed / (1 - fee)
    return {"units": units, "total_cost": total, "cost_per_unit": round(per_unit, 2), "net_needed": round(net_needed, 2), "price_ex_tax": round(before_fee, 2), "price_incl_tax": round(before_fee * (1 + inp["tax_rate"]), 2)}


def breakeven(fee, inp=INPUTS, app=APP):
    """Units needed at the owner's price of 1,500 yen (tax included): to cover the cost, and to reach the target margin."""
    import math
    total = app["dev_hours"] * app["dev_hourly_yen"] + app["server_monthly_yen"] * app["months"]
    net = app["price_incl_tax"] / (1 + inp["tax_rate"]) * (1 - fee)
    return {"fee": fee, "net_per_unit": round(net, 2), "total_cost": total, "breakeven_units": math.ceil(total / net), "target_margin_units": math.ceil(total / (net * (1 - inp["target_margin"])))}


def build_spec():
    return {"format": "pricing-estimate/1", "isProvisional": True,
            "note": "Arithmetic only, all provisional, and not advice. The base-wig prices are reported by an unopened AI overview and are not verified. The materials, hours, hourly rates, overhead, margin, development cost, unit counts and store fee are assumptions to be replaced by the owner's real numbers. The store fee is general knowledge, not verified. No payment is taken anywhere and no pressure is used. The wig in the owner's photo is a third-party work whose rights are not known; nothing from it is stored.",
            "inputs": INPUTS, "wigs": [wig_row(*w) for w in WIGS], "app_inputs": APP, "app_rows": [app_row(u) for u in APP["units"]], "app_rows_small_business": [app_row(u, fee=APP["store_fee_small_business_reported"]) for u in APP["units"]], "app_at_owner_price": {"standard_fee": breakeven(APP["store_fee"]), "small_business_fee_reported": breakeven(APP["store_fee_small_business_reported"])},
            "sources": {"wig_prices": "reported: an AI overview pasted by the owner, links not opened", "mother_salon_price": "reported by the owner"},
            "rights_flag": "the photographed wig is a third-party work; selling copies or using the photo in a banner needs the rights holders' permission"}


def build_xlsx(path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    a = wb.active
    a.title = "入力"
    a["A1"], a["A1"].font = "見積もりの入力(仮。あなたの実際の数字に置き換えてください)", Font(bold=True, size=13)
    rows = [("税率", INPUTS["tax_rate"], "一般の数字"), ("素材費(花・金箔・布など、円)", INPUTS["materials_yen"], "仮"), ("作業時間(時間)", INPUTS["labour_hours"], "仮"), ("時給(円)", INPUTS["hourly_yen"], "仮"),
            ("諸経費率", INPUTS["overhead_rate"], "仮"), ("目標利益率", INPUTS["target_margin"], "仮"), ("お母様のお店の販売価格(税込・円)", INPUTS["mother_salon_price_incl_tax"], "あなたからの情報")]
    for i, (k, v, n) in enumerate(rows):
        r = 3 + i
        a.cell(r, 1, k)
        a.cell(r, 2, v).fill = PatternFill("solid", fgColor="FFF2CC")
        a.cell(r, 3, n)
    a.column_dimensions["A"].width, a.column_dimensions["C"].width = 40, 18
    w = wb.create_sheet("ウィッグの原価")
    heads = ["型番", "区分", "基本の価格(税込)", "税抜", "原価(税抜)", "諸経費込", "目標利益率での販売価格(税抜)", "同(税込)", "12,000円での利益率", "出所"]
    for j, h in enumerate(heads):
        w.cell(1, 1 + j, h).font = Font(bold=True)
    for i, (name, kind, incl) in enumerate(WIGS):
        r = 2 + i
        w.cell(r, 1, name)
        w.cell(r, 2, kind)
        w.cell(r, 3, incl).fill = PatternFill("solid", fgColor="FFF2CC")
        w.cell(r, 4, "=C%d/(1+入力!$B$3)" % r)
        w.cell(r, 5, "=D%d+入力!$B$4+入力!$B$5*入力!$B$6" % r)
        w.cell(r, 6, "=E%d*(1+入力!$B$7)" % r)
        w.cell(r, 7, "=F%d/(1-入力!$B$8)" % r)
        w.cell(r, 8, "=G%d*(1+入力!$B$3)" % r)
        w.cell(r, 9, "=(入力!$B$9/(1+入力!$B$3)-F%d)/(入力!$B$9/(1+入力!$B$3))" % r)
        w.cell(r, 10, "報告(AIの要約・未確認)")
    for col, wd in zip("ABCDEFGHIJ", (34, 12, 16, 12, 12, 12, 26, 14, 18, 24)):
        w.column_dimensions[col].width = wd
    s = wb.create_sheet("アプリの価格")
    s["A1"], s["A1"].font = "Sonnet Browser 単体アプリ(メモリーカードと開発者ツール)の価格の見積もり(仮)", Font(bold=True, size=13)
    ins = [("開発時間(時間)", APP["dev_hours"], "仮"), ("開発の時給(円)", APP["dev_hourly_yen"], "仮"), ("サーバー費(月、円)", APP["server_monthly_yen"], "仮(静的な配布なら0)"), ("運用月数", APP["months"], "仮"),
           ("ストア手数料率", APP["store_fee"], "一般の知識・未確認"), ("(参考)小規模事業者の手数料率", APP["store_fee_small_business_reported"], "報告・未確認")]
    for i, (k, v, n) in enumerate(ins):
        s.cell(3 + i, 1, k)
        s.cell(3 + i, 2, v).fill = PatternFill("solid", fgColor="FFF2CC")
        s.cell(3 + i, 3, n)
    for j, h in enumerate(["想定販売本数(仮)", "総コスト", "1本あたりのコスト", "必要な手取り(1本)", "手数料前・税抜の価格", "税込の価格"]):
        s.cell(11, 1 + j, h).font = Font(bold=True)
    for i, u in enumerate(APP["units"]):
        r = 12 + i
        s.cell(r, 1, u).fill = PatternFill("solid", fgColor="FFF2CC")
        s.cell(r, 2, "=$B$3*$B$4+$B$5*$B$6")
        s.cell(r, 3, "=B%d/A%d" % (r, r))
        s.cell(r, 4, "=C%d/(1-入力!$B$8)" % r)
        s.cell(r, 5, "=D%d/(1-$B$7)" % r)
        s.cell(r, 6, "=E%d*(1+入力!$B$3)" % r)
    s["A15"], s["A15"].font = "あなたの価格案での損益分岐", Font(bold=True)
    labels = [("販売価格(税込・円、あなたの案)", APP["price_incl_tax"], None), ("税抜", "=B16/(1+入力!$B$3)", None), ("手数料後の手取り(1本)", "=B17*(1-$B$7)", "=B17*(1-$B$8)"), ("総コスト", "=$B$3*$B$4+$B$5*$B$6", "=B19"),
              ("損益分岐の本数", "=ROUNDUP(B19/B18,0)", "=ROUNDUP(C19/C18,0)"), ("目標利益率に届く本数", "=ROUNDUP(B19/(B18*(1-入力!$B$8)),0)", "=ROUNDUP(C19/(C18*(1-入力!$B$8)),0)")]
    s["B15"], s["C15"] = "標準の手数料", "小規模事業者(報告・未確認)"
    for i, (k, b, c) in enumerate(labels):
        s.cell(16 + i, 1, k)
        cell = s.cell(16 + i, 2, b)
        if i == 0:
            cell.fill = PatternFill("solid", fgColor="FFF2CC")
        if c is not None:
            s.cell(16 + i, 3, c)
    for col, wd in zip("ABCDEF", (34, 16, 26, 20, 22, 14)):
        s.column_dimensions[col].width = wd
    wb.save(path)


if __name__ == "__main__":
    (HERE / "play/pricing_estimate.json").write_text(json.dumps(build_spec(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    build_xlsx(HERE / "play/pricing_estimate.xlsx")
    print("wrote play/pricing_estimate.json and .xlsx (recalculate with the xlsx skill's recalc.py)")
