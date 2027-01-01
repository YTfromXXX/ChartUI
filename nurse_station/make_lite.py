#!/usr/bin/env python3
"""Builds nurse_station_lite.tgz: the screen, the twenty-question tool and the data they need, about 250 KB. No tests, no deploy templates, no keys, no personal data.

  python nurse_station/make_lite.py [out.tgz] [--frontend]     (--frontend: the screen only)

The bundle unpacks into one folder, nurse_station_lite/. Offline; standard library only."""
import gzip
import hashlib
import io
import pathlib
import re
import sys
import tarfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = ["gui/index.html", "gui/style.css", "gui/console.js", "gui/console_model.js", "gui/demo_data.js", "gui/serve.py", "gui/build_single.py", "gui/console_single.html",
         "prewriting.py", "play/ch7_prewriting.json", "play/travel_log.json", "deck/deck_plan.json", "docs/research/venetian_solitaire_ledger.json"]
FRONTEND = ["gui/index.html", "gui/style.css", "gui/console.js", "gui/console_model.js", "gui/demo_data.js", "gui/serve.py", "gui/build_single.py"]      # the screen only: no data tools, no notes
README_SRC = "docs/lite_readme.md"
SECRETISH = [re.compile(p) for p in (r"AKIA[0-9A-Z]{16}", "-" * 5 + r"BEGIN [A-Z ]*PRIVATE KEY" + "-" * 5, r"sk-[A-Za-z0-9]{20,}", r"ghp_[A-Za-z0-9]{30,}", r"[\w.+-]+@[\w-]+\.[\w.-]+")]
MAX_BYTES = 600_000


class LiteError(ValueError):
    pass


def _collect(files=None):
    out = {}
    for rel in (FILES if files is None else files) + [README_SRC]:
        data = (HERE / rel).read_bytes()
        text = data.decode("utf-8")
        for pat in SECRETISH:
            m = pat.search(text)
            if m:
                raise LiteError("%s looks like it holds a secret or an address: %r" % (rel, m.group()[:12]))
        out["README.md" if rel == README_SRC else rel] = data
    if sum(len(v) for v in out.values()) > MAX_BYTES:
        raise LiteError("the lite bundle must stay small")
    return out


def build(out="nurse_station_lite.tgz", frontend=False):
    files = _collect(FRONTEND if frontend else None)
    bio = io.BytesIO()
    with gzip.GzipFile(fileobj=bio, mode="wb", compresslevel=9, mtime=0) as gz, tarfile.open(fileobj=gz, mode="w") as tf:      # mtime=0: the same input always gives the same bytes
        for rel in sorted(files):
            info = tarfile.TarInfo("nurse_station_lite/" + rel)
            info.size = len(files[rel])
            info.mtime = 0
            info.mode = 0o644
            tf.addfile(info, io.BytesIO(files[rel]))
    data = bio.getvalue()
    pathlib.Path(out).write_bytes(data)
    return {"files": len(files), "bytes": sum(len(v) for v in files.values()), "tgz_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--frontend"]
    r = build(args[0] if args else "nurse_station_lite.tgz", frontend="--frontend" in sys.argv)
    print("wrote: %d files, %d bytes (%d bytes compressed), sha256 %s" % (r["files"], r["bytes"], r["tgz_bytes"], r["sha256"]))
