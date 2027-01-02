"""The botanical tiers follow the rules of cure_oracle/space_sensor.py exactly (same θ and ε tables), by position; cure_oracle itself is untouched."""
import importlib.util
import pathlib
import re

from cure_oracle import space_sensor as ss
from cure_oracle import verify

ROOT = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("sigma_botanical", ROOT / "nurse_station/deck/sigma_botanical.py")
sb = importlib.util.module_from_spec(sp)
sp.loader.exec_module(sb)
OLD = ("MAGNET", "ACCEL", "GYRO", "GRAVITY", "ATOMIC")
NEW = ("FLOWER", "HAIR", "SNAKE", "TREE", "ERA")
SENSORS = {"MAGNET": "bartington-fluxgate-SN1", "ACCEL": "imu-accelerometer-SN2", "GYRO": "honeywell-gyro-SN200", "GRAVITY": "muquans-atom-gravimeter-SN042", "ATOMIC": "atomic-clock-SN5"}


def test_same_theta_and_epsilon_as_the_original_for_every_tier_over_a_grid():
    n = 0
    for old, new in zip(OLD, NEW):
        for q in [i / 20 for i in range(21)]:
            for noise in range(-140, -59, 5):
                want = ss.compute_cal_sig(SENSORS[old], q, float(noise))
                assert want["sensor_name"] == old, (old, want)
                got = sb.code_for(new, q, float(noise))
                assert got == want["sig"].replace(old, new, 1), (old, q, noise, got, want["sig"])
                n += 1
    assert n == 5 * 21 * 17


def test_the_new_pattern_is_the_old_one_with_the_names_replaced_and_matches_only_new_codes():
    old_pat = verify_pattern = None
    src = (ROOT / "cure_oracle/verify.py").read_text(encoding="utf-8")
    m = re.search(r'r"\^\(MAGNET\|ACCEL\|GYRO\|GRAVITY\|ATOMIC\)(.*?)\$"', src)
    assert m
    assert sb.CODE.pattern == "^(FLOWER|HAIR|SNAKE|TREE|ERA)" + m.group(1) + "$"
    assert sb.CODE.match("FLOWER-φ.618-ε.001") and not sb.CODE.match("MAGNET-φ.618-ε.001") and not sb.CODE.match("FLOWER-φ.618-ε.002") and not sb.CODE.match("時代-φ.618-ε.001")
    assert all(not re.match(sb.CODE.pattern, c) for c in ("flower-φ.618-ε.001", "FLOWER-φ.618-ε.001 ", "FLOWER_φ.618-ε.001"))


def test_tiers_are_in_the_same_order_and_points_as_the_original():
    t = sb.tier_table()
    assert [x["old_sensor_tier"] for x in t] == list(OLD) and [x["code_prefix"] for x in t] == list(NEW) and [x["pts"] for x in t] == [1, 2, 3, 4, 5]
    assert [x["kanji"] for x in t] == ["花", "髪", "蛇", "木", "時代"] and [x["english"] for x in t] == ["flower", "hair", "snake", "tree", "era"]
    assert [x["kanji_characters"] for x in t] == [1, 1, 1, 1, 2]
