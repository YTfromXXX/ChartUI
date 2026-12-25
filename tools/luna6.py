#!/usr/bin/env python3
"""luna-6 on the command line: offline, deterministic answers from the project's own files. No network, no key.

  python tools/luna6.py "第7拍 山"
  python tools/luna6.py --json "失敗は数式で書く"
  python tools/luna6.py --remember "第7拍"        # also append the exchange to local_memory/luna6_history.jsonl (hash-chained)
  python tools/luna6.py --verify-history           # check that chain
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datasets.teaching_corpus.luna6_offline_engine import Luna6  # noqa: E402
from datasets.teaching_corpus.luna6_memory import Luna6Memory  # noqa: E402


def main(argv):
    if "--verify-history" in argv:
        v = Luna6Memory().verify()
        print(json.dumps(v, ensure_ascii=False))
        return 0 if v["ok"] else 1
    as_json = "--json" in argv
    q = " ".join(a for a in argv if not a.startswith("--"))
    engine = Luna6()
    r = Luna6Memory().ask(engine, q) if "--remember" in argv else engine.answer(q)
    print(json.dumps(r, ensure_ascii=False, indent=1) if as_json else r["text"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
