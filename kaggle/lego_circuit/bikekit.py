"""The "IBM bike kit" as described by the user: a virtual 3-4 qubit terminal whose qubit count can be changed once an API key is present. Local pure-Python simulation only.

Nothing here contacts a service. The key is never read, stored or logged: `unlocked(env)` only tests that the variable named IBM_DASH_API_KEY is non-empty (a name taken from the user's
words; I cannot confirm any such service exists). Without it the kit stays at 3 qubits. All of it is classical simulation of a tiny circuit; not a quantum computer, no security claim.
`holo_map` turns a 400-year (= 400 light-year, light-travel) span into rings of reaction values: ring r at r years has fraction r/400, and the circuit rotates every qubit by pi*fraction
(RY) and chains CNOTs 0->1->...; at fraction 0 the kit is all zeros, at fraction 1 it is the pattern 1010...
"""
import math

KEY_ENV = "IBM_DASH_API_KEY"
SPAN_YEARS = 400


def unlocked(env) -> bool:
    return bool(str(env.get(KEY_ENV, "")).strip())


class BikeKit:
    def __init__(self, qubits: int = 3, key_present: bool = False):
        self.key_present, self._n = key_present, 3
        self.set_qubits(qubits)

    @property
    def qubits(self) -> int:
        return self._n

    def set_qubits(self, n: int) -> int:
        if n not in (3, 4):
            raise ValueError("the bike kit has 3 or 4 qubits")
        if n != 3 and not self.key_present:
            raise PermissionError("changing the qubit count needs the API key to be present")
        self._n = n
        return n

    def react(self, fraction: float) -> list[float]:
        """Probabilities of the 2^n outcomes (index = sum of bit q_i << i) after RY(pi*fraction) on every qubit and CNOT 0->1->...->n-1."""
        if not (isinstance(fraction, (int, float)) and not isinstance(fraction, bool) and 0 <= fraction <= 1):
            raise ValueError("fraction must be 0..1")
        n, dim = self._n, 1 << self._n
        c, s = math.cos(math.pi * fraction / 2), math.sin(math.pi * fraction / 2)
        amp = [complex(1, 0)] + [0j] * (dim - 1)
        for q in range(n):                                   # RY on qubit q
            new = amp[:]
            for i in range(dim):
                if not (i >> q) & 1:
                    a0, a1 = amp[i], amp[i | (1 << q)]
                    new[i], new[i | (1 << q)] = c * a0 - s * a1, s * a0 + c * a1
            amp = new
        for q in range(n - 1):                               # CNOT control q, target q+1
            new = amp[:]
            for i in range(dim):
                if (i >> q) & 1:
                    new[i ^ (1 << (q + 1))] = amp[i]
            amp = new
        return [round(abs(a) ** 2, 6) for a in amp]


def holo_map(kit: BikeKit, years: int = SPAN_YEARS, step: int = 50) -> list[dict]:
    if not (isinstance(years, int) and 0 < years <= SPAN_YEARS and isinstance(step, int) and 0 < step <= years):
        raise ValueError("years must be 1..400 and step 1..years")
    rings = []
    for r in range(0, years + 1, step):
        p = kit.react(r / SPAN_YEARS)
        peak = max(range(len(p)), key=lambda i: (p[i], -i))
        rings.append({"ly": r, "years": r, "fraction": round(r / SPAN_YEARS, 6), "peak": format(peak, f"0{kit.qubits}b")[::-1], "peak_p": p[peak], "probs": p})
    return rings
