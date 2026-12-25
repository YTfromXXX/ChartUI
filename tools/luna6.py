#!/usr/bin/env python3
"""luna-6 on the command line: offline, deterministic answers from the project's own files. No network, no key.

  python tools/luna6.py "第7拍 山"
  python tools/luna6.py --json "失敗は数式で書く"
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datasets.teaching_corpus.luna6_offline_engine import Luna6  # noqa: E402


def main(argv):
    as_json = "--json" in argv
    q = " ".join(a for a in argv if a != "--json")
    r = Luna6().answer(q)
    print(json.dumps(r, ensure_ascii=False, indent=1) if as_json else r["text"])


if __name__ == "__main__":
    main(sys.argv[1:])
