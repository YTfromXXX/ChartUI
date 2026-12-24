"""manga_mass_search/1 (draft): scene key "(title) : (persona count)" and bubble mass. Pure Python, offline, no model.

Adapted from the Gemini-side proposal; differences are deliberate (see docs/plans/2026-12-24_manga_mass_review.md):
  * bubble mass M = A * sum(w_i), with w_i = (1 + ln tf) * idf over character bigrams, NOT L2-normalised
    (an L2 norm of a TF-IDF row is a constant and would make M depend on the area ratio alone);
  * M is reported relative to the largest raw mass in the corpus, so M is in (0, 1];
  * a persona is counted when its known speaker label has a line with M >= theta (theta = 0.15, 仮 / provisional);
    a classifier is not used for scripts whose speakers are known;
  * the query search ranks by the share of the query's bigrams found in the scene text, then by mass.
The area ratio A is panel-layout data we do not have for the plays: `panels_from_play` uses a stand-in (line length
relative to the longest line of its scene) and says so in every result.
"""
import math
import pathlib
import re
from collections import Counter

from .namespace import gemini_candy_flash_botanicalCRN_os_import as NAMESPACE
from . import mentesearch_main as msm

FORMAT = "manga_mass_search/1"
THETA_PROVISIONAL = 0.15
HERE = pathlib.Path(__file__).resolve().parent / "banquet"


def _bigrams(s):
    s = re.sub(r"\s+", "", s)
    return [s[i:i + 2] for i in range(len(s) - 1)] or ([s] if s else [])


def panels_from_play():
    """Panels of the five-act play: speaker, text, scene title; area_ratio is a stand-in from line length."""
    names = {h for h in msm.HOST_ALIAS.values()} | {p["name"] for p in __import__("json").load(open(HERE / "personas.json"))["personas"]}
    scene, out, n = None, [], 0
    for line in (HERE / "long_table.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("### 第"):
            scene = line.lstrip("# ").strip()
            continue
        if line.startswith("## 4."):
            break
        if scene is None or line.startswith(("(", "（", "#")):
            continue
        m = re.match(r"^(\S+) (.+)$", line)
        if not m:
            continue
        who = msm.HOST_ALIAS.get(m.group(1), m.group(1))
        if who in names:
            n += 1
            out.append({"panel_id": "p%03d" % n, "scene_title": scene, "speaker": who, "text": m.group(2).strip()})
    longest = {}
    for p in out:
        longest[p["scene_title"]] = max(longest.get(p["scene_title"], 1), len(p["text"]))
    for p in out:
        p["bubble_area_ratio"] = round(len(p["text"]) / longest[p["scene_title"]], 4)
    return out


class MangaMassSearch:
    def __init__(self, panels, theta=THETA_PROVISIONAL, area_source="given"):
        if not panels:
            raise ValueError("no panels")
        for p in panels:
            if not 0 < p["bubble_area_ratio"] <= 1:
                raise ValueError("bubble_area_ratio must be in (0, 1]: %s" % p["panel_id"])
        self.theta, self.area_source = theta, area_source
        self.panels = [dict(p) for p in panels]
        docs = [Counter(_bigrams(p["text"])) for p in self.panels]
        df = Counter(g for d in docs for g in d)
        n = len(docs)
        idf = {g: math.log((1 + n) / (1 + c)) + 1 for g, c in df.items()}
        for p, d in zip(self.panels, docs):
            p["density"] = sum((1 + math.log(tf)) * idf[g] for g, tf in d.items())
            p["raw_mass"] = p["bubble_area_ratio"] * p["density"]
        top = max(p["raw_mass"] for p in self.panels)
        for p in self.panels:
            p["mass"] = round(p["raw_mass"] / top, 4)
        a_seats, b_seats = msm.seats()
        self._side = {**{s: "A" for s in a_seats}, **{s: "B" for s in b_seats}}

    def scenes(self):
        out = {}
        for p in self.panels:
            out.setdefault(p["scene_title"], []).append(p)
        res = []
        for title, ps in out.items():
            active = sorted({p["speaker"] for p in ps if p["mass"] >= self.theta})
            ma = sum(p["mass"] for p in ps if self._side.get(p["speaker"]) == "A")
            mb = sum(p["mass"] for p in ps if self._side.get(p["speaker"]) == "B")
            tot = ma + mb
            res.append({
                "format": FORMAT, "namespace": NAMESPACE,
                "key": "(%s) : (%d)" % (title, len(active)),
                "scene_title": title, "persona_count": len(active), "active_personas": active,
                "total_mass": round(sum(p["mass"] for p in ps), 4),
                "mass_A_to_B": "%.3f : %.3f" % (ma / tot, mb / tot) if tot else None,
                "panels": len(ps), "theta": self.theta,
                "provisional": "仮（閾値 θ=%s は暫定）" % self.theta,
                "area_source": self.area_source,
            })
        return res

    def search(self, query, top_k=3):
        q = set(_bigrams(query))
        res = []
        for s in self.scenes():
            text = " ".join(p["text"] for p in self.panels if p["scene_title"] == s["scene_title"])
            have = set(_bigrams(text))
            cov = len(q & have) / len(q) if q else 0.0
            if cov > 0:
                res.append(dict(s, query_coverage=round(cov, 4)))
        res.sort(key=lambda r: (-r["query_coverage"], -r["total_mass"], r["key"]))
        return res[:top_k]
