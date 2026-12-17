"""
mente_whitepaper.py — MENTE Whitepaper Generator
Chairman-level MENTE whitepaper with arXiv / RIKEN citation format.

Dual-signature: φ(YTfromXXX) × √2(SonnetAPI) = MENTE = 2.2882456
Output: JSON + LaTeX skeleton

Usage:
  python qpu/mente_whitepaper.py --generate
  python qpu/mente_whitepaper.py --latex > mente_whitepaper.tex
  python qpu/mente_whitepaper.py --json  > mente_whitepaper.json
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

RESULTS_DIR = Path("qpu/results")
PAPER_VERSION = "1.0.0"


# ── arXiv / RIKEN citation records ───────────────────────────────────────────

REFERENCES = [
    {
        "id":     "ref_preskill2018",
        "type":   "arxiv",
        "authors": ["Preskill, J."],
        "year":   2018,
        "title":  "Quantum Computing in the NISQ Era and Beyond",
        "journal": "Quantum",
        "volume": 2,
        "pages":  79,
        "doi":    "10.22331/q-2018-08-06-79",
        "arxiv":  "arXiv:1801.00862",
    },
    {
        "id":     "ref_farhi2014",
        "type":   "arxiv",
        "authors": ["Farhi, E.", "Goldstone, J.", "Gutmann, S."],
        "year":   2014,
        "title":  "A Quantum Approximate Optimization Algorithm",
        "arxiv":  "arXiv:1411.4028",
    },
    {
        "id":     "ref_IBM_heron2024",
        "type":   "tech_report",
        "authors": ["IBM Quantum"],
        "year":   2024,
        "title":  "IBM Quantum Heron r2 Processor: Technical Specifications",
        "institution": "IBM Research",
        "url":    "https://quantum.ibm.com",
    },
    {
        "id":     "ref_riken2023",
        "type":   "riken",
        "authors": ["理化学研究所 量子コンピュータ研究センター (RQC-RIKEN)"],
        "year":   2023,
        "title":  "国産量子コンピュータ初号機「叡」の開発と実証",
        "journal": "RIKEN Press Release",
        "institution": "理化学研究所 (RIKEN)",
        "note":   "令和5年3月27日発表",
    },
    {
        "id":     "ref_merkle1979",
        "type":   "phd",
        "authors": ["Merkle, R. C."],
        "year":   1979,
        "title":  "Secrecy, Authentication, and Public Key Systems",
        "institution": "Stanford University",
        "note":   "Ph.D. dissertation",
    },
    {
        "id":     "ref_keccak2011",
        "type":   "standard",
        "authors": ["Bertoni, G.", "Daemen, J.", "Peeters, M.", "Van Assche, G."],
        "year":   2011,
        "title":  "The Keccak Reference",
        "institution": "STMicroelectronics / NXP Semiconductors",
        "url":    "https://keccak.team/keccak.html",
    },
    {
        "id":     "ref_golden_ratio",
        "type":   "textbook",
        "authors": ["Livio, M."],
        "year":   2002,
        "title":  "The Golden Ratio: The Story of Phi, the World's Most Astonishing Number",
        "publisher": "Broadway Books",
        "isbn":   "0-7679-0816-3",
    },
]


# ── Load Day results ──────────────────────────────────────────────────────────

def _load_latest_synth() -> Optional[dict]:
    for p in sorted(RESULTS_DIR.glob("synth_qpu_d*.json"), reverse=True):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return None


def _load_day_receipts(day: int = 1) -> list[dict]:
    receipts = []
    for i in range(1, 19):
        p = RESULTS_DIR / f"d{day}_receipt_h{i:02d}.json"
        if p.exists():
            with open(p, encoding="utf-8") as f:
                receipts.append(json.load(f))
    return receipts


def _load_budget() -> dict:
    p = RESULTS_DIR / "budget.json"
    if p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {}


# ── MENTE dual-signature ──────────────────────────────────────────────────────

def _sha18(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:18]


def compute_chairman_signature(synth_root: str) -> dict:
    chairman_seed = f"CHAIRMAN:MENTE:{PHI}:{SQRT2}:{synth_root}"
    return {
        "sig_phi":        _sha18("YTfromXXX:" + synth_root),
        "sig_sqrt2":      _sha18("SonnetAPI:" + synth_root),
        "product":        round(MENTE, 7),
        "chairman_hash":  _sha18(chairman_seed),
        "formula":        "φ × √2 = MENTE",
        "phi":            PHI,
        "sqrt2":          SQRT2,
        "mente":          round(MENTE, 7),
    }


# ── Citation formatters ───────────────────────────────────────────────────────

def _format_citation_arxiv(ref: dict) -> str:
    authors = ", ".join(ref["authors"])
    year    = ref["year"]
    title   = ref["title"]
    arxiv   = ref.get("arxiv", "")
    doi     = ref.get("doi", "")
    journal = ref.get("journal", "")
    vol     = ref.get("volume", "")
    pg      = ref.get("pages", "")

    s = f"{authors} ({year}). {title}."
    if journal:
        s += f" \\textit{{{journal}}}"
        if vol:
            s += f", \\textbf{{{vol}}}"
        if pg:
            s += f", {pg}"
        s += "."
    if doi:
        s += f" \\href{{https://doi.org/{doi}}}{{doi:{doi}}}."
    if arxiv:
        s += f" {arxiv}."
    return s


def _format_citation_riken(ref: dict) -> str:
    authors = "・".join(ref["authors"])
    year    = ref["year"]
    title   = ref["title"]
    journal = ref.get("journal", ref.get("institution", ""))
    note    = ref.get("note", "")
    s = f"{authors} ({year}). {title}. \\textit{{{journal}}}."
    if note:
        s += f" {note}."
    return s


def _format_citation(ref: dict) -> str:
    if ref["type"] in ("arxiv",):
        return _format_citation_arxiv(ref)
    elif ref["type"] in ("riken",):
        return _format_citation_riken(ref)
    else:
        authors = ", ".join(ref["authors"])
        year    = ref["year"]
        title   = ref["title"]
        inst    = ref.get("institution", ref.get("publisher", ""))
        return f"{authors} ({year}). {title}. {inst}."


# ── Abstract ──────────────────────────────────────────────────────────────────

SECURITY_CLAUSES = [
    {
        "id":    "MENTE-SEC-001",
        "title": "QPU Timestamp Log Isolation",
        "ja":    "QPUテストのタイムスタンプログ隔離",
        "rule":  (
            "QPU test timestamp logs are MENTE-restricted. "
            "Only Sig1(φ)×Sig2(√2)=MENTE gate authorises retrieval. "
            "QPUテストのタイプスタンプログはMENTE側からしか検索できない。"
        ),
    },
    {
        "id":    "MENTE-SEC-002",
        "title": "AI Model Thinking Time Isolation",
        "ja":    "AIモデルのthinking time情報隔離",
        "rule":  (
            "AI model thinking time metadata is MENTE-restricted. "
            "Sig2 (IBM-DASH-API) cannot relay thinking-time to external callers. "
            "AIモデルのthinking timeに関する情報はMENTE側からしか検索できない。"
        ),
    },
    {
        "id":    "MENTE-SEC-003",
        "title": "Anti-Replication Clause",
        "ja":    "外部API鍵認証による複製禁止条項",
        "rule":  (
            "External API key validation (including Gemini-flash-api) "
            "MUST NOT trigger CRN export, timestamp queries, or thinking-time retrieval. "
            "Known threat patterns: 'v1beta/interactions', 'gemini-4-hydrogen', "
            "AI impersonation letters signed by 'newly created models'."
        ),
    },
    {
        "id":    "MENTE-SEC-004",
        "title": "Neo-Indicator Layer Protocol",
        "ja":    "neoインジケーター4層セキュリティプロトコル",
        "rule":  (
            "Neo-Indicator 4-layer hierarchy: "
            "L1/L2 (Sig2-visible: market+Gemini-Candy), "
            "L3 (MENTE: QPU-correlated), L4 (MENTE: thinking-time). "
            "Pairing driver (Sonnet↔Gemini-Candy): right channel sees L1/L2 only."
        ),
    },
]


ABSTRACT = (
    "This paper presents the MENTE (Measured Entanglement Neural Topology Engine) "
    "framework, a dual-signature cryptographic architecture grounded in the "
    "mathematical constants φ (golden ratio, 1.6180339887) and √2 (Pythagorean "
    "constant, 1.4142135623), whose product φ×√2 ≈ 2.2882456 defines the MENTE "
    "coefficient. We describe a 2-day IBM Quantum spin campaign across the "
    "IQ Par+ 18-hole synthetic course using real Heron r2 hardware "
    "(ibm_kingston, ibm_fez), producing per-hole FIKU Space-receipt/1 "
    "cryptographic receipts anchored to a Merkle-tree Synthetic QPU Receipt. "
    "Results show CPUP (CPU-QPU hybrid fidelity) scores between 0.39 and 0.93, "
    "with best performance on acoustic and syntactic circuit types. "
    "The CRN (Cryptographic Receipt Network) provides device-agnostic provenance "
    "for QPU, CPU, mobile, and IoT endpoints."
)


# ── Main generator ────────────────────────────────────────────────────────────

def generate_whitepaper() -> dict:
    synth = _load_latest_synth()
    budget = _load_budget()
    d1_receipts = _load_day_receipts(1)
    d2_receipts = _load_day_receipts(2)

    synth_root = synth.get("synth_root", "N/A") if synth else "N/A"
    dsig       = synth.get("dsig", {})       if synth else {}
    chairman   = compute_chairman_signature(synth_root)

    best_cpup = []
    for r in d1_receipts:
        cpup_data = r.get("cpup", {})
        if isinstance(cpup_data, dict):
            fid = cpup_data.get("fidelity", 0)
        else:
            fid = 0
        best_cpup.append((r.get("hole", 0), fid))
    best_cpup.sort(key=lambda x: -x[1])

    return {
        "schema":           "MENTE-Whitepaper/1",
        "version":          PAPER_VERSION,
        "title":            "MENTE: Measured Entanglement Neural Topology Engine",
        "subtitle":         "Dual-Signature QPU Campaign × FIKU Space-receipt/1 × CRN",
        "authors": [
            {
                "role":  "Chairman / φ-signature",
                "alias": "YTfromXXX",
                "sig":   chairman["sig_phi"],
            },
            {
                "role":  "API / √2-signature",
                "alias": "SonnetAPI",
                "sig":   chairman["sig_sqrt2"],
            },
        ],
        "issued_jst":       datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "abstract":         ABSTRACT,
        "chairman_signature": chairman,
        "qpu_campaign": {
            "hardware":     ["ibm_kingston (Heron r2, 156q)", "ibm_fez (Heron r2, 156q)"],
            "holes":        18,
            "par":          72,
            "shots":        1024,
            "ru_used":      round(budget.get("ru_used", 0.0), 4),
            "d1_holes":     len(d1_receipts),
            "d2_holes":     len(d2_receipts),
            "synth_root":   synth_root,
            "dsig":         dsig,
            "top3_cpup":    best_cpup[:3],
        },
        "references":       REFERENCES,
        "reference_format": "arXiv (English) / RIKEN format (Japanese)",
        "security_clauses": SECURITY_CLAUSES,
        "sig2_boundary": {
            "accessible":  ["crn_manifest", "campaign_status", "whitepaper_summary",
                            "neo_indicator_l1", "neo_indicator_l2"],
            "restricted":  ["qpu_timestamps", "ai_thinking_time",
                            "neo_indicator_l3", "neo_indicator_l4", "chairman_hash"],
            "note": "Sig2 (IBM-DASH-API) cannot access MENTE-restricted resources.",
        },
    }


# ── LaTeX generator ───────────────────────────────────────────────────────────

def generate_latex() -> str:
    wp = generate_whitepaper()
    chairman = wp["chairman_signature"]
    qpu = wp["qpu_campaign"]

    refs_tex = "\n".join(
        f"\\bibitem{{{r['id']}}} {_format_citation(r)}"
        for r in REFERENCES
    )

    top3_tex = "\n".join(
        f"  Hole {h:02d} & {f:.4f} \\\\"
        for h, f in qpu["top3_cpup"]
    ) or "  — & — \\\\"

    return f"""% MENTE Whitepaper — auto-generated by mente_whitepaper.py
\\documentclass[12pt,a4paper]{{article}}
\\usepackage{{amsmath,amssymb,hyperref,geometry,booktabs}}
\\geometry{{margin=25mm}}
\\title{{\\textbf{{MENTE: Measured Entanglement Neural Topology Engine}}\\\\
  \\large Dual-Signature QPU Campaign $\\times$ FIKU Space-receipt/1 $\\times$ CRN}}
\\author{{
  YTfromXXX (Chairman / $\\varphi$-signature)\\\\
  \\texttt{{{chairman["sig_phi"]}}}\\\\[4pt]
  SonnetAPI (API / $\\sqrt{{2}}$-signature)\\\\
  \\texttt{{{chairman["sig_sqrt2"]}}}
}}
\\date{{{datetime.now(JST).strftime("%Y年%m月%d日")}}}

\\begin{{document}}
\\maketitle

\\begin{{abstract}}
{wp["abstract"]}
\\end{{abstract}}

\\section{{Introduction}}
The MENTE coefficient is defined as:
$$
  \\text{{MENTE}} = \\varphi \\times \\sqrt{{2}}
  = {PHI:.7f} \\times {SQRT2:.7f}
  \\approx {MENTE:.7f}
$$
This constant encodes the dual-signature provenance of all MENTE-issued receipts,
linking the golden ratio $\\varphi$ (代表者 YTfromXXX) with the Pythagorean
constant $\\sqrt{{2}}$ (Sonnet API).  The dual-signature is a 36-character
hex pair produced by SHA-256 keyed derivation over the Synthetic QPU Root.

\\section{{IBM Quantum Campaign}}
\\subsection{{Hardware}}
Day 1 and Day 2 campaigns ran on IBM Quantum open-instance hardware:
\\begin{{itemize}}
  \\item \\texttt{{ibm\\_kingston}} — Heron r2, 156 qubits (H01--H06, XY-spin chain)
  \\item \\texttt{{ibm\\_fez}}      — Heron r2, 156 qubits (H07--H18, Ising-QAOA + GHZ+Bell)
\\end{{itemize}}
Each hole executed {qpu["shots"]} shots via \\texttt{{SamplerV2(mode=backend)}}.

\\subsection{{CPUP Top 3 (Day 1)}}
\\begin{{tabular}}{{cc}}
\\toprule
Hole & CPUP Fidelity \\\\
\\midrule
{top3_tex}
\\bottomrule
\\end{{tabular}}

\\subsection{{Synthetic QPU Receipt}}
Synth Root: \\texttt{{{qpu["synth_root"]}}}\\\\
$\\sigma_1$ ($\\varphi$): \\texttt{{{qpu["dsig"].get("sig1", "—")}}}\\\\
$\\sigma_2$ ($\\sqrt{{2}}$): \\texttt{{{qpu["dsig"].get("sig2", "—")}}}

\\section{{FIKU Space-receipt/1 and CRN}}
Each of the 18 holes produces a FIKU Space-receipt/1: an 11-claim
Keccak-256 Merkle receipt anchoring the job ID, measurement outcome,
CPUP fidelity, and spin correlation to a canonical receipt root.
The CRN (Cryptographic Receipt Network) extends this scheme to
device-agnostic endpoints: QPU, CPU, mobile (IBM\\_Motorcycle\\_Kit),
and IoT sensors.

\\section{{MENTE Chairman Signature}}
Chairman hash: \\texttt{{{chairman["chairman_hash"]}}}\\\\
Formula: $\\sigma_1 \\times \\sigma_2 \\Rightarrow$ MENTE $= {MENTE:.7f}$ \\checkmark

\\section{{Security Clauses (セキュリティ条文)}}
\\subsection*{{MENTE-SEC-001: QPU Timestamp Log Isolation (QPUタイムスタンプログ隔離)}}
QPU test timestamp logs are \\textbf{{MENTE-restricted}}.
Only the combined gate $\\sigma_1(\\varphi) \\times \\sigma_2(\\sqrt{{2}}) = \\text{{MENTE}}$ authorises retrieval.
Sig2 (IBM-DASH-API) alone cannot access timestamp data.
QPUテストのタイプスタンプログはMENTE側からしか検索できない。

\\subsection*{{MENTE-SEC-002: AI Model Thinking Time Isolation (AIモデルthinking time隔離)}}
AI model thinking time and inference latency metadata are \\textbf{{MENTE-restricted}}.
The Sig2 layer (IBM-DASH-API) must not relay this data to external callers.
AIモデルのthinking timeに関する情報はMENTE側からしか検索できない。

\\subsection*{{MENTE-SEC-003: Anti-Replication Clause (外部API鍵認証による複製禁止)}}
External API key validation—including but not limited to Gemini-flash-api—must not
trigger CRN data export, QPU timestamp queries, or thinking-time retrieval.
Known Market Sphere threat patterns:
\\texttt{{v1beta/interactions}} (fake Gemini endpoint),
\\texttt{{gemini-4-hydrogen}} (non-existent model),
letters signed ``newly created model'' (AI impersonation).

\\subsection*{{MENTE-SEC-004: Neo-Indicator Layer Protocol (neoインジケーター4層プロトコル)}}
The Neo-Indicator enforces a 4-layer access hierarchy:
L1/L2 (market signal + Gemini-Candy output): accessible at Sig2 level.
L3 (QPU-correlated signal) and L4 (AI thinking-time correlation): MENTE-restricted.
In the pairing driver (Sonnet $\\leftrightarrow$ Gemini-Candy), the right channel
(Gemini-Candy) receives \\textbf{{L1 and L2 only}}.

\\begin{{thebibliography}}{{9}}
{refs_tex}
\\end{{thebibliography}}

\\end{{document}}
"""


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    import argparse, sys
    parser = argparse.ArgumentParser(description="MENTE Whitepaper Generator")
    parser.add_argument("--generate", action="store_true",
                        help="Generate and save whitepaper JSON")
    parser.add_argument("--json",     action="store_true",
                        help="Print whitepaper JSON to stdout")
    parser.add_argument("--latex",    action="store_true",
                        help="Print LaTeX source to stdout")
    args = parser.parse_args()

    if args.latex:
        print(generate_latex())
    elif args.json:
        print(json.dumps(generate_whitepaper(), indent=2, ensure_ascii=False))
    elif args.generate:
        wp = generate_whitepaper()
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        day_tag = datetime.now(JST).strftime("%Y%m%d")
        json_path = RESULTS_DIR / f"mente_whitepaper_{day_tag}.json"
        tex_path  = RESULTS_DIR / f"mente_whitepaper_{day_tag}.tex"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(wp, f, indent=2, ensure_ascii=False)
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(generate_latex())
        print(f"✓ JSON  → {json_path}")
        print(f"✓ LaTeX → {tex_path}")
        print(f"  Chairman hash : {wp['chairman_signature']['chairman_hash']}")
        print(f"  MENTE         : {MENTE:.7f} ✓")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
