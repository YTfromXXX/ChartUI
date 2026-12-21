"""Sensor coordinate sources. The default provider is SIMULATED; plug a real one in with a callable."""
from __future__ import annotations
import random, time
from typing import Callable

AXES = ("MAGNET", "ACCEL", "GYRO", "GRAVITY", "ATOMIC")
Provider = Callable[[], dict]

def simulated() -> dict:
    r = random.SystemRandom(); g = lambda mu, sd: round(r.gauss(mu, sd), 6)
    return {
        "source": "simulated",
        "MAGNET":  {"x": g(20, 5), "y": g(0, 5), "z": g(-40, 5), "unit": "uT"},
        "ACCEL":   {"x": g(0, .05), "y": g(0, .05), "z": g(9.81, .05), "unit": "m/s^2"},
        "GYRO":    {"x": g(0, .01), "y": g(0, .01), "z": g(0, .01), "unit": "rad/s"},
        "GRAVITY": {"x": 0.0, "y": 0.0, "z": g(9.80665, .001), "unit": "m/s^2"},
        "ATOMIC":  {"tai_minus_utc_s": 37, "t_ns": time.time_ns(), "unit": "ns"},
    }

def read(provider: Provider | None = None) -> dict:
    data = (provider or simulated)()
    missing = [a for a in AXES if a not in data]
    if missing: raise ValueError(f"provider missing {missing}")
    return data
