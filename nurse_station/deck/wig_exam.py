#!/usr/bin/env python3
"""The Updoll stylist test (a FICTIONAL simulation) of gemRed's botanical shop: wig products scored 80 or more are sorted into the 89-point and the 99-point groups, then the 12th place of the final ranking is computed with the (invented) participants and gemRed herself built into it.
Reference functions, the checker and an exam-sheet writer. Offline; standard library only.

  python deck/wig_exam.py        writes docs/wig_exam.md"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
KIND_ORDER = {"product": 0, "participant": 1, "gemRed": 2}
TARGET_RANK = 12
POINTS = {"q1": 20, "q2": 40, "q3": 40}


class ExamError(ValueError):
    pass


def load(rel="play/wig_exam.json"):
    return json.loads((HERE / rel).read_text(encoding="utf-8"))


def eligible(products, threshold=80):
    """Question 1: the products that scored 80 or more."""
    return [p for p in products if p["score"] >= threshold]


def sort_groups(products):
    """Question 2: the 80+ products sorted into the 99-point and the 89-point groups (each in the rank order below)."""
    e = eligible(products)
    key = lambda p: (-p["detail"], p["id"])
    return {"99": sorted([p for p in e if p["score"] == 99], key=key), "89": sorted([p for p in e if p["score"] == 89], key=key)}


def entries(data):
    """The final ranking pool: every 80+ product, every participant and gemRed herself."""
    out = [{"id": p["id"], "kind": "product", "score": p["score"], "detail": p["detail"]} for p in eligible(data["products"])]
    out += [{"id": q["id"], "kind": "participant", "score": q["score"], "detail": q["detail"]} for q in data["participants"]]
    g = data["gemRed"]
    out.append({"id": g["id"], "kind": "gemRed", "score": g["score"], "detail": g["detail"]})
    return out


def rank(pool):
    """Score high to low; at equal scores products come before participants and gemRed last; then the detail score high to low; then the id."""
    return sorted(pool, key=lambda e: (-e["score"], KIND_ORDER[e["kind"]], -e["detail"], e["id"]))


def nth(data, n=TARGET_RANK):
    r = rank(entries(data))
    if not 1 <= n <= len(r):
        raise ExamError("rank out of range")
    return r[n - 1]


def grade(data, answers):
    """Score one sheet out of 100: q1 count (20), q2 groups (40, partial credit by items placed right), q3 the 12th entry (40; 20 if the score is right but the entry is not)."""
    prods = data["products"]
    a1 = len(eligible(prods))
    g = sort_groups(prods)
    total = len(g["99"]) + len(g["89"])
    s1 = POINTS["q1"] if answers.get("q1") == a1 else 0
    right = len(set(answers.get("q2", {}).get("99", [])) & {p["id"] for p in g["99"]}) + len(set(answers.get("q2", {}).get("89", [])) & {p["id"] for p in g["89"]})
    wrong = len(set(answers.get("q2", {}).get("99", [])) - {p["id"] for p in g["99"]}) + len(set(answers.get("q2", {}).get("89", [])) - {p["id"] for p in g["89"]})
    s2 = max(0, round(POINTS["q2"] * (right - wrong) / total)) if total else 0
    t = nth(data)
    ans3 = answers.get("q3")
    s3 = POINTS["q3"] if ans3 == t["id"] else (POINTS["q3"] // 2 if ans3 in {e["id"] for e in entries(data)} and next(e for e in entries(data) if e["id"] == ans3)["score"] == t["score"] else 0)
    return {"q1": s1, "q2": s2, "q3": s3, "total": s1 + s2 + s3}


def answer_key(data):
    g = sort_groups(data["products"])
    t = nth(data)
    r = rank(entries(data))
    return {"q1": len(eligible(data["products"])), "q2": {"99": [p["id"] for p in g["99"]], "89": [p["id"] for p in g["89"]]}, "q3": t["id"], "ranking": [e["id"] for e in r], "pool_size": len(r)}


def check(d):
    if d.get("format") != "wig-exam/1" or d.get("isProvisional") is not True:
        raise ExamError("not a provisional wig-exam/1")
    for needle in ("FICTIONAL", "simulation", "not a real qualification", "invented participants", "no real person", "nothing is uploaded", "provisional (仮)", "DEMO", "not advice"):
        if needle not in d["note"]:
            raise ExamError("note must state: " + needle)
    if d["course"]["hours"] != 38 or d["course"]["real_certification"] is not False or d["course"]["name"] != "MENTE 38時間講座(架空)":
        raise ExamError("the course is an invented 38-hour one and certifies nothing")
    prods = d["products"]
    if len(prods) != 16 or len({p["id"] for p in prods}) != 16:
        raise ExamError("sixteen distinct products")
    for p in prods:
        if sum(p["sub"].values()) != p["score"] or set(p["sub"]) != {"cut", "color", "shine", "fit"} or any(not 0 <= v <= 25 for v in p["sub"].values()) or p["detail"] != p["sub"]["fit"]:
            raise ExamError("%s: the four sub-scores sum to the score and the detail is the fit" % p["id"])
    scores = [p["score"] for p in prods]
    if scores.count(99) < 2 or scores.count(89) < 2 or not any(s < 80 for s in scores):
        raise ExamError("several 99-point and 89-point products and some below 80")
    people = d["participants"] + [d["gemRed"]]
    if len(d["participants"]) != 5 or any(not q["id"].startswith("P") or q["invented"] is not True or not 0 <= q["score"] <= 100 or not 0 <= q["detail"] <= POINTS["q3"] for q in people[:5]) or d["gemRed"]["id"] != "gemRed" or d["gemRed"]["invented"] is not True:
        raise ExamError("five invented participants and gemRed herself, inside the ranking")
    if len({e["id"] for e in entries(d)}) != len(entries(d)):
        raise ExamError("every entry has its own id")
    r = rank(entries(d))
    if len(r) < TARGET_RANK + 2:
        raise ExamError("the ranking is long enough for a 12th place")
    t = r[TARGET_RANK - 1]
    if t["kind"] != "product" or t["score"] != 89 or r[TARGET_RANK - 2]["score"] != 89 or r[TARGET_RANK]["score"] != 89:
        raise ExamError("the 12th place sits inside the 89-point group so the detail tie-break decides it")
    if d["answer_key"] != answer_key(d):
        raise ExamError("the stored answer key matches the computation")
    if d["points"] != POINTS or sum(POINTS.values()) != 100:
        raise ExamError("100 points: 20, 40 and 40")
    if d["rules"]["tie_break"] != ["score desc", "product before participant before gemRed", "detail desc", "id asc"] or d["rules"]["gemRed_in_ranking"] is not True:
        raise ExamError("tie-break rules and gemRed inside the ranking")
    blob = json.dumps({k: v for k, v in d.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "合格を保証", "資格", "免許", "認定", "就職", "年収", "@"):
        if w in blob.replace("資格や認定", ""):
            raise ExamError("banned wording: " + w)
    if len(d["guards"]) != 6:
        raise ExamError("six guards")
    return True


def sheet(d):
    k = answer_key(d)
    L = ["# Updoll 美容師テスト(架空のシミュレーション)", "", "> %s。実在の資格や認定とは無関係です。参加者はすべて架空の人物です。点数や商品は、見本(DEMO・仮)です。" % d["course"]["name"], "",
         "## 問題", "", "1. 商品 16 点のうち、80 点以上の商品は何点ですか。(%d 点)" % POINTS["q1"],
         "2. 80 点以上の商品を、99 点の群と 89 点の群に仕分けてください。(%d 点。1 つずつ部分点)" % POINTS["q2"],
         "3. 80 点以上の商品、参加者 5 人、紅(gemRed)自身を、1 つの最終ランキングに入れたとき、%d 位は誰(どの商品)ですか。(%d 点)" % (TARGET_RANK, POINTS["q3"]), "",
         "### ランキングの決め方", "", "- 得点の高い順。同点なら、商品、参加者、紅の順。それでも同じなら、詳細点(商品はフィット、参加者は問3の得点)の高い順。最後は ID の順。", "",
         "## 商品(16 点)", "", "| ID | 総合 | カット | カラー | つや | フィット |", "|---|---|---|---|---|---|"]
    for p in d["products"]:
        s = p["sub"]
        L.append("| %s | %d | %d | %d | %d | %d |" % (p["id"], p["score"], s["cut"], s["color"], s["shine"], s["fit"]))
    L += ["", "## 参加者(架空)と紅", "", "| ID | 得点 | 詳細点 |", "|---|---|---|"] + ["| %s | %d | %d |" % (q["id"], q["score"], q["detail"]) for q in d["participants"]] + ["| gemRed | %d | %d |" % (d["gemRed"]["score"], d["gemRed"]["detail"])]
    L += ["", "## 答え(出題者用)", "", "- 問1: %d 点" % k["q1"], "- 問2: 99 点の群 = %s / 89 点の群 = %s" % ("、".join(k["q2"]["99"]), "、".join(k["q2"]["89"])), "- 問3: %d 位 = %s" % (TARGET_RANK, k["q3"]),
          "- 最終ランキング(%d 件): %s" % (k["pool_size"], " > ".join(k["ranking"])), ""]
    return "\n".join(L)


if __name__ == "__main__":
    (HERE / "docs/wig_exam.md").write_text(sheet(load()), encoding="utf-8")
    print("wrote docs/wig_exam.md")
