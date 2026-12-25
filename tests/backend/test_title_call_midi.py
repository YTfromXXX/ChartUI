import csv
import pathlib
import struct
import pytest
from datasets.teaching_corpus import title_call_midi as tm, title_call_plan as tp

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/title_call/audio"


def vlq(b, i):
    n = 0
    while True:
        c = b[i]
        i += 1
        n = (n << 7) | (c & 0x7F)
        if not c & 0x80:
            return n, i


def parse(path):
    b = pathlib.Path(path).read_bytes()
    assert b[:4] == b"MThd"
    fmt, ntrk, div = struct.unpack(">HHH", b[8:14])
    i, tracks = 14, []
    for _ in range(ntrk):
        assert b[i:i + 4] == b"MTrk"
        ln = struct.unpack(">I", b[i + 4:i + 8])[0]
        d, j, t, run, ev, name = b[i + 8:i + 8 + ln], 0, 0, None, [], None
        while j < len(d):
            dt, j = vlq(d, j)
            t += dt
            st = d[j]
            if st == 0xFF:
                kind = d[j + 1]
                n, k = vlq(d, j + 2)
                data = d[k:k + n]
                j = k + n
                if kind == 3:
                    name = data.decode()
                ev.append((t, "meta", kind, data))
            else:
                if st & 0x80:
                    run, j = st, j + 1
                typ, ch = run & 0xF0, run & 0x0F
                ln2 = 1 if typ in (0xC0, 0xD0) else 2
                ev.append((t, "ch", typ, ch, tuple(d[j:j + ln2])))
                j += ln2
        tracks.append({"name": name, "ev": ev})
        i += 8 + ln
    return fmt, div, tracks


def seconds(tracks, div):
    tempos = sorted((t, int.from_bytes(d, "big")) for t, k, kind, d in [e for e in tracks[0]["ev"] if e[1] == "meta" and e[2] == 0x51])
    end = max(e[0] for tr in tracks for e in tr["ev"])
    s, cur_t, cur_us = 0.0, 0, 500000
    for t, us in tempos:
        s += (t - cur_t) * cur_us / div / 1e6
        cur_t, cur_us = t, us
    return s + (end - cur_t) * cur_us / div / 1e6


def notes(tr):
    on, out = {}, []
    for e in tr["ev"]:
        if e[1] != "ch":
            continue
        _, _, typ, ch, data = e
        key = (ch, data[0])
        if typ == 0x90 and data[1] > 0:
            assert key not in on, "overlapping same-pitch note"
            on[key] = (e[0], data[1])
        elif typ in (0x80, 0x90):
            s, v = on.pop(key)
            out.append((s, e[0], ch, data[0], v))
    assert not on
    return out


@pytest.fixture(scope="module")
def parsed():
    return parse(OUT / "title_call_draft_all.mid")


def test_header_tempo_map_and_length(parsed):
    fmt, div, tr = parsed
    assert fmt == 1 and div == 480 and [t["name"] for t in tr] == ["CONDUCTOR", "CLICK", "LUNA", "LENIA", "LENIA DRUMS"]
    tempos = [round(60_000_000 / int.from_bytes(d, "big")) for t, k, kind, d in [e for e in tr[0]["ev"] if e[1] == "meta" and e[2] == 0x51]]
    assert tempos == [90, 98, 107, 115, 123, 132, 140]
    assert abs(seconds(tr, div) - tp.build()["total_s"]) < 0.02


def test_click_counts_and_cues(parsed):
    _, _, tr = parsed
    click = notes(tr[1])
    quarters = [n for n in click if n[3] in (76, 77)]
    assert len(quarters) == 120 and sum(1 for n in quarters if n[3] == 76) == 30
    assert sum(1 for n in click if n[3] == 75) == 107                  # one soft tick per seat move
    assert [n[0] for n in click if n[3] == 56] == [15360, 23040, 30720, 38400, 46080]     # title characters on beats 3..7
    assert [n[0] for n in click if n[3] == 49] == [46080 + 16 * 480]    # subtitle crash, two bars before the end
    markers = [e[3].decode() for e in tr[0]["ev"] if e[1] == "meta" and e[2] == 6]
    assert markers.count("SUBTITLE") == 1 and sum(m.startswith("TITLE_CHAR") for m in markers) == 5


def test_subtitle_tick_is_two_bars_before_the_end(parsed):
    _, _, tr = parsed
    sub = next(e for e in tr[0]["ev"] if e[1] == "meta" and e[2] == 6 and e[3] == b"SUBTITLE")[0]
    assert sub == 57600 - 2 * 4 * 480


def test_pitches_stay_on_the_white_keys_and_ranges(parsed):
    _, _, tr = parsed
    white = {0, 2, 4, 5, 7, 9, 11}          # F lydian and A natural minor use the same seven pitch classes
    for idx, ch in ((2, 0), (3, 1)):
        ns = notes(tr[idx])
        assert ns and all(n[2] == ch and n[3] % 12 in white and 36 <= n[3] <= 96 and 1 <= n[4] <= 127 for n in ns)


def test_drum_build_and_final_silence(parsed):
    _, _, tr = parsed
    d = notes(tr[4])
    kicks = [n for n in d if n[3] == 36]
    assert not any(n[0] < 7680 for n in d)                              # nothing before beat 2
    assert all(n[0] < 46080 for n in kicks)                              # no kick in beat 7
    assert all(n[3] == 49 for n in d if n[0] >= 46080)                   # beat 7 holds only the crash


def test_regeneration_matches_committed_files(tmp_path):
    tm.write_all(tmp_path)
    for name in ("title_call_draft_all.mid", "title_call_luna.mid", "title_call_lenia.mid", "title_call_click.mid", "title_call_luna_dense_3p0.mid", "title_call_luna_ambient_4p0.mid", "cue_sheet.csv"):
        assert (tmp_path / name).read_bytes() == (OUT / name).read_bytes(), name
    rows = list(csv.DictReader(open(OUT / "cue_sheet.csv", encoding="utf-8")))
    assert [r["text"] for r in rows if r["kind"] == "title_char"] == list("一文字の差")
    assert [r["text"] for r in rows if r["kind"] == "subtitle"] == ["The Second Table"]


def test_stems_share_the_conductor():
    for name, names in (("title_call_luna.mid", ["CONDUCTOR", "LUNA"]), ("title_call_lenia.mid", ["CONDUCTOR", "LENIA", "LENIA DRUMS"]), ("title_call_click.mid", ["CONDUCTOR", "CLICK"]), ("title_call_luna_dense_3p0.mid", ["CONDUCTOR", "LUNA"]), ("title_call_luna_ambient_4p0.mid", ["CONDUCTOR", "LUNA"])):
        assert [t["name"] for t in parse(OUT / name)[2]] == names


def _seat_note_count(**kw):
    t = tm.build_tracks(**kw)[0]
    return len(t["luna"].notes) - 14                       # minus 7 pads and 7 anchor pings


def test_luna_standard_is_3p5_and_options_are_kept():
    full = _seat_note_count(luna_thin=False)
    assert full == 70
    assert _seat_note_count() == 35 and _seat_note_count() / full == 0.5          # standard: exactly 50.0%
    assert _seat_note_count(thin_distance=tm.DENSE_DISTANCE) == 41                  # dense option, 59%
    assert _seat_note_count(thin_distance=tm.AMBIENT_DISTANCE) == 27                # ambient option, 39%
    assert tm.THIN_DISTANCE == 3.5
    assert not (OUT / "title_call_luna_sparser_3p5.mid").exists()


def test_luna_kept_notes_obey_the_rule_and_b_is_accented():
    import math
    plan = tp.build()
    t, _, _, g = tm.build_tracks(plan)
    kept = {n[0] for n in t["luna"].notes if n[1] - n[0] <= 480 and n[3] % 12 != 5}   # exclude pads/pings roughly
    ev = [e for e in plan["events"] if e["seat"] in tm.HERB]
    for e in ev:
        tk = tm._tick(g, e["beat"], e["start_beat"])
        fx, fy = (int(v) for v in e["from"].split("_")[1:]) if e["from"] else (0, 0)
        tx, ty = (int(v) for v in e["to"].split("_")[1:])
        far = e["from"] is not None and math.dist((fx, fy), (tx, ty)) >= 3.5
        even_head = tk % 1920 == 0 and (tk // 1920 + 1) % 2 == 0
        if far or even_head:
            assert any(n[0] == tk for n in t["luna"].notes)
    ping = [n for n in t["luna"].notes if n[3] % 12 == 11 and n[2] == 0]
    assert ping and max(n[4] for n in ping) >= 64                            # B notes carry the accent
