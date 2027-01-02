import copy
import hashlib
import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("sonnet_manifest", NS / "deck/sonnet_manifest.py")
sm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sm)
M = json.loads((NS / "play/sonnet_browser_manifest.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_the_manifest_is_current_and_every_hash_matches_its_file():
    assert M == sm.build()
    for a in M["artifacts"]:
        b = (NS / a["path"]).read_bytes()
        assert hashlib.sha256(b).hexdigest() == a["sha256"] and len(b) == a["bytes"]
    canon = json.dumps(M["artifacts"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert M["manifest_digest_sha256"] == hashlib.sha256(canon.encode("utf-8")).hexdigest()


def test_nothing_is_deployed_or_signed_and_no_secret_is_in_the_manifest_or_the_paper():
    assert M["signatures"] == {"ed25519_holder": None, "signed_by_claude": False, "chair_signs": False}
    d = M["distribution"]
    assert d["deployed"] is False and d["claude_has_server_access"] is False and d["tokens_in_bundle"] is False
    blob = json.dumps(M, ensure_ascii=False) + PAPER
    for bad in ("@gmail", "@icloud", "@mail.com", "CURE_API_TOKENS=", "BEGIN PRIVATE", "sk-", "IBM Quantum", "crn:"):
        assert bad not in blob


def test_facts_for_136_qubits_are_recomputed_and_the_paper_states_them():
    f = M["facts_136_qubits"]
    assert f["qubits"] == 136 == 2 ** 3 * 17 and f["cards_of_12"] == 12 and f["spare"] == 8 and 12 * f["cards_of_12"] - 136 == 8
    assert f["digits_of_states_2_pow_n"] == len(str(2 ** 136)) == 41 and f["digits_of_bytes_at_16_per_amplitude"] == len(str(2 ** 136 * 16)) == 43 and f["classical_simulation_possible"] is False
    assert "12 枚(144)で、8個余る" in PAPER and "41 桁" in PAPER and "43 桁" in PAPER and "2^3·17" in PAPER


def test_the_paper_has_the_sections_the_stages_and_states_honestly_what_is_not_done():
    for h in ("## 要旨", "## 1. はじめに", "## 2. 設計思想", "## 3. 方法", "## 4. 成果物の段階", "## 5. cure-api のサーバーへの配布(計画)", "## 6. 136 量子ビットと PopKivi-OS について(未確認)", "## 7. 限界", "## 8. 再現"):
        assert h in PAPER
    assert len(re.findall(r"^\| S\d \|", PAPER, re.M)) == 7 and "S5 | cure-api のサーバーへの配布 | 未" in PAPER and "S4 | 保有者による署名 | 未" in PAPER
    assert "私は PopKivi-OS を知らず、この主張を確かめていない" in PAPER and "配布はしていない" in PAPER and "量子暗号の署名は、行っていない" in PAPER
    assert "ホログラム装置、750量子ビット以上の回路、実機は、存在しない" in PAPER and "休んでよい" in PAPER
    for bad in ("デプロイ済み", "署名済み", "配布済み", "実機で動かしました", "実機で動かした。", "今すぐ購入", "期間限定", "お急ぎください"):
        assert bad not in PAPER


def test_every_file_the_paper_names_exists():
    for p in re.findall(r"`((?:play|deck|tests)/[\w./*-]+)`", PAPER):
        if "*" in p:
            assert list((NS / p.split("*")[0].rsplit("/", 1)[0]).glob(p.rsplit("/", 1)[1])), p
        elif " " not in p and not p.startswith("python"):
            assert (NS / p).exists(), p


@pytest.mark.parametrize("edit,needle", [
    (lambda m: m["artifacts"][0].update(sha256="0" * 64), "hash"), (lambda m: m["distribution"].update(deployed=True), "deployed"), (lambda m: m["signatures"].update(ed25519_holder="ab"), "signed"),
])
def test_tampering_with_the_manifest_is_detected(edit, needle):
    m = copy.deepcopy(M)
    edit(m)
    assert m != sm.build()
