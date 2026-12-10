"""Build knot_open.html: open a .knot in the browser (WebCrypto: Ed25519 verify, then HKDF + AES-GCM decrypt), then choose what may be sent to an outside API.

The demo knot inside the page is sealed with a published DEMO secret and a throw-away demo key; it protects nothing. Use your own knot and secret locally.
The page makes no network call; "Send" is a placeholder that only shows the exact JSON and its SHA-256 digest.
"""
import hashlib, importlib.util, json, sys
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, str(here.parents[1]))
from ppc_sdk import sigma2  # noqa: E402

DEMO_SECRET = "demo-secret-not-for-real-use"


def load(name):
    s = importlib.util.spec_from_file_location(name, here / f"{name}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def data() -> dict:
    ks, mm, tube = load("knotseal"), load("meshmeta"), load("make_tube")
    key = sigma2.key_from_private(hashlib.sha256(b"knot-open-demo-key").digest())
    meta = mm.make()
    raw = ks.seal(mm.encode(meta), "meshmeta", key, DEMO_SECRET.encode())
    sc = tube.scene(); sc["meshmeta"] = meta
    return {"knot_hex": raw.hex(), "public_hex": key.public.hex(), "demo_secret": DEMO_SECRET, "scene": sc,
            "tiers": {"none": [], "summary": ["chambers", "counts"], "curves": ["chambers", "counts", "curves"], "scene": ["chambers", "counts", "curves", "meshmeta"]}}


def build() -> str:
    return (here / "knot_open.template.html").read_text().replace("__DATA__", json.dumps(data()))


if __name__ == "__main__":
    (here / "knot_open.html").write_text(build())
