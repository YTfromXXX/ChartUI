"""Measures what each crypto step costs on THIS machine, so latency-sensitive paths (scalping-style loops) pick cheap functions.
Run: python bench_crypto.py   (needs the 'cryptography' package). Numbers depend on the machine; compare, do not quote them as guarantees."""
import hashlib, hmac, importlib.util, os, statistics, sys, time
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, str(here.parents[1]))


def load(n):
    s = importlib.util.spec_from_file_location(n, here / f"{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def time_us(fn, n=2000):
    for _ in range(50):
        fn()
    runs = []
    for _ in range(5):
        t = time.perf_counter()
        for _ in range(n):
            fn()
        runs.append((time.perf_counter() - t) / n * 1e6)
    return statistics.median(runs)


def main() -> dict:
    from ppc_sdk import sigma2
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
    sl, g, ks = load("slots"), load("sendgate"), load("knotseal")
    key = sigma2.generate(); sk = ed25519.Ed25519PrivateKey.from_private_bytes(key.private); pk = sk.public_key()
    msg, sig = os.urandom(120), None
    sig = sk.sign(msg)
    k32, nonce, data = os.urandom(32), os.urandom(12), os.urandom(2048)
    aes, cha = AESGCM(k32), ChaCha20Poly1305(k32)
    api, secret = "fake-bench-key-123456", "phrase one two|1800000000|kh1-AAAA-BBBB-CCCC-DDDD"
    gate = g.Gate(api, key.public)
    s = {"chambers": ["a"], "n": 4, "curves": {"a": [0.1, 0.2, 0.3, 0.4]}}
    man = g.build_manifest(s, "curves", "gemini-flash", "bench")
    def full_check():
        ch = g.challenge("gemini-flash", "bench")
        gate.check(man, gate.sign_ticket(man, key), ch, g.respond(api, ch))
    ticket = gate.sign_ticket(man, key); ch0 = g.challenge("gemini-flash", "bench"); pr0 = g.respond(api, ch0)
    ops = {
        "rolling_code (HMAC-SHA256)": lambda: sl.rolling_code(secret, 123456, 0.82),
        "check_code (3 ticks)": lambda: sl.check_code(secret, "00000000", 1_800_000_000),
        "key_handle": lambda: g.key_handle(api),
        "Ed25519 sign": lambda: sk.sign(msg),
        "Ed25519 verify": lambda: pk.verify(sig, msg),
        "AES-256-GCM seal 2 KB": lambda: aes.encrypt(nonce, data, b"h"),
        "ChaCha20-Poly1305 seal 2 KB": lambda: cha.encrypt(nonce, data, b"h"),
        "SHA-256 2 KB": lambda: hashlib.sha256(data).digest(),
        "gate.check, verify only (ticket+proof)": lambda: gate.check(man, ticket, ch0, pr0, now=ch0["exp"] - 1),
        "ticket+proof+check, all three": full_check,
    }
    return {k: round(time_us(f), 1) for k, f in ops.items()}


if __name__ == "__main__":
    for k, v in main().items():
        print(f"{k:42s}{v:10.1f} us")
