"""luna-6: the fully offline, deterministic persona that keeps answering when no paid API quota is left.

No network, no key, no model. It reads the project's own files (plays, mass evidence, title-call coordinates, cue sheet, MIDI asset
list, sample GraphQL operations through the in-process runtime) and assembles an answer from them with fixed templates.
Every answer ends with FOOTER, so nobody can mistake it for a paid-model answer. All numbers keep their 仮 (provisional) flag.
"""
import csv
import hashlib
import json
import pathlib
import re

from datasets.teaching_corpus import manga_mass as mm

ROOT = pathlib.Path(__file__).resolve().parents[2]
FOOTER = "[mode: luna-6 / offline-deterministic / no-api-quota-used]"
RESEARCHERS = ["シグマ", "レジャー", "コミット", "マス", "フリーダ", "オブザ"]
PLAYS = {"banquet": (ROOT / "datasets/teaching_corpus/banquet/long_table.md", ()),
         "second": (ROOT / "datasets/teaching_corpus/plays/second_play.md", RESEARCHERS)}
SHAPE_WORDS = {"LINE": ("LINE", "一列", "縦隊"), "CIRCLE": ("CIRCLE", "円", "包囲"), "CROSS": ("CROSS", "十字"), "TRIANGLE": ("TRIANGLE", "三角"),
               "SPIRAL": ("SPIRAL", "螺旋"), "KNOT": ("KNOT", "結び目"), "MOUNTAIN": ("MOUNTAIN", "山")}
SHAPES = list(SHAPE_WORDS)


def _bigrams(s):
    s = re.sub(r"\s+", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)} or ({s} if s else set())


class Luna6:
    def __init__(self):
        self.engines = {}
        for key, (path, extra) in PLAYS.items():
            panels = mm.panels_from_play(path, extra)
            for p in panels:
                p["play"] = key
            self.engines[key] = mm.MangaMassSearch(panels, area_source="stand-in from line length (no panel-layout data)")
        self.scenes = {k: {s["scene_title"]: s for s in e.scenes()} for k, e in self.engines.items()}
        self.coords = json.load(open(ROOT / "datasets/teaching_corpus/fiku_7beats_coords.json", encoding="utf-8"))
        ev = json.load(open(ROOT / "datasets/teaching_corpus/ledger/mass_evidence.json", encoding="utf-8"))["rows"]
        self.evidence = {r["text_sha256"]: r for r in ev}
        self.cues = list(csv.DictReader(open(ROOT / "docs/title_call/audio/cue_sheet.csv", encoding="utf-8")))
        self.ring, self.operations = {"value": 0.5, "label": "DEMO"}, []
        try:                                             # the in-process GraphQL runtime (graphql-core); no server, no network
            from graphql import execute, parse
            from python_vm_api import graphql_runtime as rt
            doc = parse(rt.SAMPLE_QUERIES)
            self.operations = [d.name.value for d in doc.definitions]
            r = execute(rt.make_schema(), doc, operation_name="RingDemo")
            if r.errors is None:
                self.ring = {"value": r.data["overlayRing"]["value"], "label": r.data["overlayRing"]["label"]}
        except ImportError:
            pass                                          # graphql-core missing: the constant demo ring above stays

    # -- matching ------------------------------------------------------------------------------------------
    def _best_line(self, q):
        qb = _bigrams(q)
        best = None
        for key, eng in self.engines.items():
            for p in eng.panels:
                cov = len(qb & _bigrams(p["text"])) / len(qb) if qb else 0.0
                if cov > 0 and (best is None or (cov, p["mass"]) > (best[0], best[1]["mass"])):
                    best = (cov, p, key)
        return best

    def _beat(self, q):
        m = re.search(r"(?:第\s*(\d)\s*拍|拍\s*(\d)|beat\s*(\d))", q, re.I)
        if m:
            n = int(next(g for g in m.groups() if g))
            return n if 1 <= n <= 7 else None
        up = q.upper()
        for i, shape in enumerate(SHAPES, 1):
            if any(w.upper() in up for w in SHAPE_WORDS[shape]):
                return i
        return None

    # -- answer --------------------------------------------------------------------------------------------
    def answer(self, query):
        q = str(query).strip()
        lines, facts = [], {"query": q, "line": None, "scene": None, "beat": None}
        hit = self._best_line(q) if q else None
        if hit:
            cov, p, key = hit
            scene = self.scenes[key][p["scene_title"]]
            digest = hashlib.sha256(p["text"].encode("utf-8")).hexdigest()
            ev = self.evidence.get(digest)
            top = ev["top_terms"] if ev else self.engines[key].top_terms(p, 5)
            facts["line"] = {"play": key, "panel_id": p["panel_id"], "speaker": p["speaker"], "text": p["text"], "mass": p["mass"],
                             "coverage": round(cov, 4), "top_terms": [t["term"] for t in top], "evidence": "ledger" if ev else "computed"}
            facts["scene"] = {"key": scene["key"], "total_mass": scene["total_mass"], "persona_count": scene["persona_count"],
                              "mass_share_A": scene["mass_share_A"], "mass_share_B": scene["mass_share_B"], "unsided": scene["unsided_mass_share"]}
            lines.append("一番近い台詞（%s・%s）: 「%s」 — %s" % (key, p["panel_id"], p["text"], p["speaker"]))
            lines.append("場面 %s ／ 総質量 %s（仮）／ A %s・B %s・席なし %s" % (scene["key"], scene["total_mass"], scene["mass_share_A"], scene["mass_share_B"], scene["unsided_mass_share"]))
            lines.append("この台詞の質量 %s（仮）。効いた文字2グラム: %s（根拠: %s）" % (p["mass"], " / ".join(facts["line"]["top_terms"]), "台帳" if ev else "その場で計算"))
        n = self._beat(q)
        if n:
            b = self.coords["beats"][n - 1]
            cue = next(r for r in self.cues if r["kind"] == "beat" and r["text"].startswith("BEAT %d " % n))
            cells = {s["seat"]: s["cell"] for s in b["seats"]}
            midi = ROOT / "docs/title_call/audio/title_call_luna.mid"
            facts["beat"] = {"beat": n, "shape": b["shape"], "bpm": b["bpm"], "start_s": b["start_s"], "seats": len(b["seats"]),
                             "luna": cells["ルナ"], "lenia": cells["レニア・フェアリー"], "cue_at_s": float(cue["at_s"]),
                             "midi_sha256_12": hashlib.sha256(midi.read_bytes()).hexdigest()[:12]}
            lines.append("第%d拍 %s: %d BPM、開始 %.3f 秒、席 %d。ルナ %s、レニア・フェアリー %s。MIDIキュー: %s 秒（標準ルナ35音版 %s…）。"
                         % (n, b["shape"], b["bpm"], b["start_s"], len(b["seats"]), cells["ルナ"], cells["レニア・フェアリー"], cue["at_s"], facts["beat"]["midi_sha256_12"]))
        if not lines:
            lines.append("一致する台詞も拍も見つかりません（出典なしのため答えません）。聞けること: 台詞の言葉、第1〜7拍、LINE/CIRCLE/CROSS/TRIANGLE/SPIRAL/KNOT/MOUNTAIN。")
        lines.append("署名の表示: PROVISIONAL / DEMO（数値は仮、面積比は台詞長による代用値、リングは DEMO 固定）。")
        text = "\n".join(lines + [FOOTER])
        return {"text": text, "footer": FOOTER, "facts": facts, "ring": self.ring, "operations": self.operations, "network": False}
