import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from python_vm_api import vm_bridge as vb
import importlib.util

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rds", ROOT / "tools/render_dock_svg.py")
rds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rds)
NS = {"s": "http://www.w3.org/2000/svg"}


def test_svg_is_well_formed_with_twenty_slots_matching_the_dock():
    svg = rds.render()
    root = ET.fromstring(svg.encode("utf-8"))
    slots = root.findall(".//s:g[@data-state]", NS)
    assert len(slots) == 20
    dock = vb.channel_dock(False)
    assert [s.get("data-state") for s in slots[:19]] == [c["doorState"] for c in dock] and slots[19].get("data-state") == "AVAILABLE"
    assert {s.get("data-state") for s in slots} >= {"AVAILABLE", "NO_ENTRY", "ZZZ"}


def test_it_is_self_contained_and_safe_inside_an_img_tag():
    svg = rds.render()
    for bad in ("<script", "href=", "xlink", "<image", "<foreignObject", "url(", "javascript:", "http://", " on", "@import", "<iframe"):
        if bad == "http://":
            assert svg.count("http://") == 1 and 'xmlns="http://www.w3.org/2000/svg"' in svg          # only the XML namespace
        elif bad == " on":
            assert not re.search(r"\son[a-z]+=", svg)
        else:
            assert bad not in svg, bad
    assert len(svg.encode()) < 60_000 and svg.startswith('<?xml version="1.0" encoding="UTF-8"?>')


def test_it_is_labelled_demo_and_not_a_signature_status_and_respects_reduced_motion():
    svg = rds.render()
    assert "DEMO / PROVISIONAL" in svg and "not a signature or receipt status" in svg and "DUAL_SIGNED" not in svg
    assert "prefers-reduced-motion: reduce" in svg and ".motion{display:none}" in svg
    root = ET.fromstring(svg.encode())
    animated = root.findall(".//s:animate", NS)
    assert animated
    assert all(e.get("repeatCount") == "indefinite" for e in animated)
    for g in root.findall(".//s:g[@class='motion']", NS):
        assert g.find(".//s:animate", NS) is not None or g.find("s:line", NS) is not None


def test_deterministic_and_offline_view_differs_only_where_the_rules_do(tmp_path):
    assert rds.render() == rds.render()
    out = tmp_path / "d.svg"
    r = subprocess.run([sys.executable, str(ROOT / "tools/render_dock_svg.py"), "--out", str(out), "--offline"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0 and "luna-6 offline" in out.read_text(encoding="utf-8")
    assert (ROOT / "docs/mobile/dock_demo.svg").read_text(encoding="utf-8") == rds.render(False)          # the committed picture is current


def test_text_is_escaped():
    assert rds.escape("<a & b>") == "&lt;a &amp; b&gt;"
