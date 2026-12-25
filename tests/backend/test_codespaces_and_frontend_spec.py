import json
import pathlib
import re
import subprocess
import sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
KEYLIKE = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|hf_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN)")


def test_devcontainer_is_valid_and_holds_no_secret():
    d = json.load(open(ROOT / ".devcontainer/devcontainer.json"))
    assert d["postCreateCommand"] == "bash .devcontainer/setup.sh" and (ROOT / ".devcontainer/setup.sh").exists()
    assert "node" in json.dumps(d["features"]) and "python" in d["image"]
    assert list(d["secrets"]) == ["PAID_CHAIR_API_KEY"] and "value" not in d["secrets"]["PAID_CHAIR_API_KEY"]
    for f in (".devcontainer/devcontainer.json", ".devcontainer/setup.sh", ".github/copilot-instructions.md"):
        assert not KEYLIKE.search((ROOT / f).read_text(encoding="utf-8")), f


def test_keys_are_git_ignored_and_not_tracked():
    ignore = (ROOT / ".gitignore").read_text()
    assert "keys/" in ignore.split("\n") and "*.sigkey" in ignore.split("\n")
    tracked = subprocess.run(["git", "ls-files", "keys", "*.sigkey"], cwd=ROOT, capture_output=True, text=True).stdout
    assert tracked.strip() == ""


def test_copilot_instructions_state_the_chair_rules():
    t = (ROOT / ".github/copilot-instructions.md").read_text(encoding="utf-8")
    for needle in ("luna-6", "[mode: luna-6 / offline-deterministic / no-api-quota-used]", "Never sign", "PROVISIONAL / DEMO", "Codespaces Secrets",
                   "not a signing key", "402/429", "DEMO"):
        assert needle in t


def test_generated_ts_files_match_the_schema(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "tools/gen_ts_types.py"), str(tmp_path)], check=True, capture_output=True)
    for name in ("schema-types.ts", "operations.ts"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (ROOT / "frontend_next_spec/src/generated" / name).read_text(encoding="utf-8"), name


def test_types_cover_every_schema_name_and_operation():
    graphql = pytest.importorskip("graphql")
    sch = graphql.build_schema((ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8"))
    ts = (ROOT / "frontend_next_spec/src/generated/schema-types.ts").read_text(encoding="utf-8")
    for name, t in sch.type_map.items():
        if name.startswith("__") or name in ("Query", "Subscription", "ID", "String", "Int", "Float", "Boolean"):
            continue
        assert re.search(r"export (interface|type) %s\b" % name, ts), name
        if isinstance(t, graphql.GraphQLEnumType):
            assert all('"%s"' % v in ts for v in t.values)
        else:
            assert all(re.search(r"\b%s\??:" % f, ts) for f in t.fields)
    ops = (ROOT / "frontend_next_spec/src/generated/operations.ts").read_text(encoding="utf-8")
    doc = graphql.parse((ROOT / "python_vm_api/sample_queries.graphql").read_text(encoding="utf-8"))
    names = [d.name.value for d in doc.definitions]
    assert len(names) == 10 and all("export type %sResult" % n in ops for n in names)
    assert graphql.validate(sch, doc) == []


def test_footer_constant_matches_python_and_hooks_use_generated_operations():
    from datasets.teaching_corpus import luna6_offline_engine as l6
    assert 'LUNA6_FOOTER = "%s"' % l6.FOOTER in (ROOT / "frontend_next_spec/src/constants.ts").read_text(encoding="utf-8")
    hooks = (ROOT / "frontend_next_spec/src/hooks.ts").read_text(encoding="utf-8")
    for c in ("PACKAGE_OVERVIEW", "SIGNATURE_BADGES", "TITLE_CALL_BEAT", "STREAM_BEATS", "RING_DEMO", "RING_OPT_IN", "LUNA6_ASK", "CHANNEL_DOCK", "ZAP_CHANNEL"):
        assert c in hooks


def test_frontend_spec_has_no_logos_mock_values_or_keys():
    bad = ["84.2", "CONNECTED", "ACTIVE", "2.288", "デンソー", "Denso", "<img", ".png", ".svg", "process.env.API_KEY", "apiKey"]
    for p in (ROOT / "frontend_next_spec/src").rglob("*"):
        if p.is_file() and "generated" not in p.parts:
            t = p.read_text(encoding="utf-8")
            assert not KEYLIKE.search(t), p
            for w in bad:
                assert w not in t, (p.name, w)


def test_ring_and_consent_defaults_in_the_ui_layer():
    page = (ROOT / "frontend_next_spec/src/components/BookRackPage.tsx").read_text(encoding="utf-8")
    assert "useState(false)" in page and "gaze opt-in (off = DEMO)" in page
    hooks = (ROOT / "frontend_next_spec/src/hooks.ts").read_text(encoding="utf-8")
    assert "skip: consent" in hooks and "skip: !consent" in hooks
    badge = (ROOT / "frontend_next_spec/src/components/Sig2Badge.tsx").read_text(encoding="utf-8")
    assert "PROVISIONAL_LABEL" in badge and 'status === "DUAL_SIGNED"' in badge


def test_root_tsconfig_excludes_the_spec_folder():
    assert "frontend_next_spec" in json.load(open(ROOT / "tsconfig.json"))["exclude"]


def test_free_tier_key_field_keeps_the_key_in_memory_only():
    src = (ROOT / "frontend_next_spec/src/components/FreeTierKeyField.tsx").read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("/**", "*", "//")))
    for w in ("localStorage", "sessionStorage", "document.cookie", "indexedDB", "fetch(", "XMLHttpRequest", "console.", "navigator.sendBeacon", "WebSocket"):
        assert w not in code, w
    assert 'type="password"' in code and "useState" in code
    all_src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "frontend_next_spec/src").rglob("*.ts*") if "generated" not in p.parts)
    for w in ("localStorage", "sessionStorage", "document.cookie"):
        assert w not in all_src, w
