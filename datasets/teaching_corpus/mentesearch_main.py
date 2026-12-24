"""mentesearch-main/1: two independent silhouettes answering from their own corpora.

Call form (one form for all 18 seats and the two hosts):
    <persona>.(query, context_refs)      ->  silhouette.persona("セージ")(query, context_refs)

Contract
  * Silhouette A = Luna side: the 10 herb/spice seats + Luna.  Silhouette B = Lenia Fairy side: the 8 flower seats + Lenia.
  * A and B never read each other's output or corpus. A `context_ref` that names a line of the other silhouette is an error.
  * An answer is a verbatim line of the silhouette's own corpus with its source id. Nothing is generated. No matching line
    means status "no_source" and no answer text.
  * No network access; no key is read.
The retrieval score (share of the query's character bigrams found in the line) is a plain string measure, not a model's judgement.
"""
import copy
import json
import pathlib
import re

from .namespace import gemini_candy_flash_botanicalCRN_os_import as NAMESPACE

FORMAT = "mentesearch-main/1"
HERE = pathlib.Path(__file__).resolve().parent / "banquet"
HOST_ALIAS = {"ルナ": "ルナ", "レニア": "レニア・フェアリー"}


class CrossReference(ValueError):
    """A context ref points at the other silhouette's lines."""


class UnknownRef(ValueError):
    pass


def _bigrams(s):
    s = re.sub(r"\s+", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def _score(q, t):
    a, b = _bigrams(q), _bigrams(t)
    return len(a & b) / len(a) if a and b else 0.0


def load_lines():
    """Persona lines of the five-act play: [{id, persona, text}] in file order. Original text of this project."""
    personas = json.load(open(HERE / "personas.json"))
    names = {p["name"] for p in personas["personas"]} | {h["name"] for h in personas["host_seats"]}
    out, n = [], 0
    in_play = False
    for line in (HERE / "long_table.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## 3."):
            in_play = True
            continue
        if line.startswith("## 4."):
            break
        if not in_play or line.startswith(("#", "(", "（")):
            continue
        m = re.match(r"^(\S+) (.+)$", line)
        if not m:
            continue
        who = HOST_ALIAS.get(m.group(1), m.group(1))
        if who in names:
            n += 1
            out.append({"id": "banquet:l%03d" % n, "persona": who, "text": m.group(2).strip()})
    return out


def seats():
    d = json.load(open(HERE / "personas.json"))
    herb = [p["name"] for p in d["personas"] if p["group"] == "herb"] + ["ルナ"]
    flower = [p["name"] for p in d["personas"] if p["group"] == "flower"] + ["レニア・フェアリー"]
    return herb, flower


class Persona:
    def __init__(self, silhouette, name):
        self._s, self.name = silhouette, name

    def __call__(self, query, context_refs=()):
        return self._s.call(self.name, query, context_refs)


class Silhouette:
    def __init__(self, label, persona_names, lines):
        self.label = label
        self.persona_names = tuple(persona_names)
        # private deep copy: nothing is shared with the other silhouette
        self._lines = tuple(copy.deepcopy([l for l in lines if l["persona"] in self.persona_names]))
        self._ids = {l["id"] for l in self._lines}

    def persona(self, name):
        if name not in self.persona_names:
            raise KeyError("%s is not a seat of silhouette %s" % (name, self.label))
        return Persona(self, name)

    def _check_refs(self, refs, foreign_ids):
        for r in refs:
            if r in foreign_ids:
                raise CrossReference("%s belongs to the other silhouette" % r)
            if r not in self._ids:
                raise UnknownRef(r)

    def call(self, persona, query, context_refs=(), _foreign_ids=frozenset()):
        if persona not in self.persona_names:
            raise KeyError(persona)
        refs = list(context_refs)
        self._check_refs(refs, _foreign_ids)
        q = " ".join(query) if isinstance(query, (list, tuple)) else str(query)
        pool = [l for l in self._lines if l["persona"] == persona and (not refs or l["id"] in refs)]
        best = max(pool, key=lambda l: (_score(q, l["text"]), -int(l["id"].split("l")[-1])), default=None)
        sc = _score(q, best["text"]) if best else 0.0
        base = {"format": FORMAT, "namespace": NAMESPACE, "silhouette": self.label, "persona": persona,
                "query": q, "generated": False, "score_kind": "bigram_coverage"}
        if best is None or sc <= 0:
            return dict(base, status="no_source", answer=None, sources=[], score=round(sc, 4))
        return dict(base, status="ok", answer=best["text"], sources=[best["id"]], score=round(sc, 4))

    def best(self, query, context_refs=(), _foreign_ids=frozenset()):
        outs = [self.call(p, query, context_refs, _foreign_ids) for p in self.persona_names]
        ok = [o for o in outs if o["status"] == "ok"]
        return max(ok, key=lambda o: (o["score"], o["persona"]), default=outs[0] if outs else None) if ok else dict(
            outs[0], persona=None, status="no_source", answer=None, sources=[], score=0.0)


class MenteSearchMain:
    def __init__(self, lines=None):
        lines = load_lines() if lines is None else lines
        herb, flower = seats()
        self.A = Silhouette("A", herb, lines)
        self.B = Silhouette("B", flower, lines)

    def ask_both(self, query, context_refs=()):
        """Each silhouette gets the query and only its own refs; neither sees the other's result."""
        refs = list(context_refs)
        ra = [r for r in refs if r in self.A._ids]
        rb = [r for r in refs if r in self.B._ids]
        unknown = [r for r in refs if r not in self.A._ids and r not in self.B._ids]
        if unknown:
            raise UnknownRef(unknown[0])
        a = self.A.best(query, ra)
        b = self.B.best(query, rb)
        return {"format": FORMAT, "namespace": NAMESPACE, "A": a, "B": b,
                "sources": sorted(set(a["sources"]) | set(b["sources"]))}
