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
import hashlib
import json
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


def panels_from_play(path=None, extra_names=()):
    """Panels of a play file: speaker, text, scene title; area_ratio is a stand-in from line length.
    Scenes start at "### 第..." headings; the five-act banquet file stops at its "## 4." heading."""
    path = pathlib.Path(path) if path else HERE / "long_table.md"
    names = set(msm.HOST_ALIAS.values()) | {p["name"] for p in json.load(open(HERE / "personas.json"))["personas"]} | set(extra_names)
    scene, out, n = None, [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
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
        self._idf, self._top = idf, None
        for p, d in zip(self.panels, docs):
            p["density"] = sum((1 + math.log(tf)) * idf[g] for g, tf in d.items())
            p["raw_mass"] = p["bubble_area_ratio"] * p["density"]
        top = max(p["raw_mass"] for p in self.panels)
        self._top = top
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
            all_m = sum(p["mass"] for p in ps)
            res.append({
                "format": FORMAT, "namespace": NAMESPACE,
                "key": "(%s) : (%d)" % (title, len(active)),
                "scene_title": title, "persona_count": len(active), "active_personas": active,
                "total_mass": round(sum(p["mass"] for p in ps), 4),
                "mass_A_to_B": "%.3f : %.3f" % (ma / tot, mb / tot) if tot else None,
                "mass_share_A": round(ma / all_m, 4) if all_m else 0.0, "mass_share_B": round(mb / all_m, 4) if all_m else 0.0,
                "unsided_mass_share": round(1 - tot / all_m, 4) if all_m else 0.0,   # mass of speakers that belong to neither silhouette (e.g. the researchers)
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

    # ---- evidence for sources-ledger -------------------------------------------------------------
    def top_terms(self, panel, k=5):
        """The k character bigrams that add most to this panel's mass. Contributions are additive:
        sum over ALL bigrams of the panel equals panel["mass"] (up to rounding)."""
        tf = Counter(_bigrams(panel["text"]))
        stripped = re.sub(r"\s+", "", panel["text"])
        rows = []
        for g, c in tf.items():
            w = (1 + math.log(c)) * self._idf[g]
            rows.append({"term": g, "tf": c, "idf": round(self._idf[g], 4), "weight": round(w, 4),
                         "mass_contribution": round(panel["bubble_area_ratio"] * w / self._top, 4),
                         "first_index_in_stripped_text": stripped.find(g)})
        rows.sort(key=lambda r: (-r["weight"], r["term"]))
        return rows[:k]

    def ledger_rows(self, source="datasets/teaching_corpus/banquet/long_table.md", k=5):
        out = []
        for p in self.panels:
            tt = self.top_terms(p, k)
            out.append({
                "id": "mass:" + p["panel_id"], "kind": "mass_evidence", "format": FORMAT, "namespace": NAMESPACE,
                "work": source + " (original text of this project)", "scene_title": p["scene_title"],
                "speaker": p["speaker"], "text_sha256": hashlib.sha256(p["text"].encode("utf-8")).hexdigest(),
                "bubble_area_ratio": p["bubble_area_ratio"], "area_source": self.area_source,
                "mass": p["mass"], "theta": self.theta, "active": p["mass"] >= self.theta,
                "top_terms": tt,
                "explained_share": round(sum(t["mass_contribution"] for t in tt) / p["mass"], 4) if p["mass"] else 0.0,
                "provisional": "仮（閾値 θ=%s は暫定。面積比は台詞長による代用値で、作品の質を測るものではない）" % self.theta,
            })
        return out


def write_ledger(path, k=5):
    e = MangaMassSearch(panels_from_play(), area_source="stand-in from line length (no panel-layout data)")
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"format": "sources-ledger-mass/1", "rows": e.ledger_rows(k=k)}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(e.panels)


if __name__ == "__main__":
    import sys
    print(write_ledger(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "ledger/mass_evidence.json"), "rows written")
