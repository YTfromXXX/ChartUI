import copy
import hashlib
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("poster_math", NS / "deck/poster_math.py")
pm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pm)
S = json.loads((NS / "play/poster_math.json").read_text(encoding="utf-8"))
HTML = (NS / "play/poster_math.html").read_text(encoding="utf-8")


def test_valid_current_deterministic_black_page_and_code_drawn():
    assert pm.check(S, HTML) is True and HTML == pm.build_html(S) and 'fill="#0d0d0d"' in HTML and "<mask" in HTML and "<image" not in HTML and 'style="' not in HTML


def test_lemma_holds_for_every_natural_number_up_to_5000_and_the_table_values_are_right():
    for n in range(1, 5001):
        c, r = pm.C(n), pm.r(n)
        assert 12 * c - r == n and 0 <= r <= 11 and (r == 0) == (n % 12 == 0)
    assert [(x["n"], x["C"], x["r"]) for x in S["table"]] == [(256, 22, 8), (744, 62, 0), (756, 63, 0)]
    assert [x["factors"] for x in S["table"]] == ["2^8", "2^3·3·31", "2^2·3^3·7"] and 744 == 3 * 248 and 2**3 * 3 * 31 == 744 and 2**2 * 3**3 * 7 == 756


def test_the_digest_is_the_sha256_of_the_statements_and_the_signature_slots_are_empty_and_the_chair_never_signs():
    assert S["digest_sha256"] == hashlib.sha256("\n".join(S["statements"]).encode("utf-8")).hexdigest() and S["digest_sha256"][:32] in HTML and S["digest_sha256"][32:] in HTML
    sg = S["signatures"]
    assert sg["ed25519_holder"] is None and sg["post_quantum"] is None and sg["signed_by_claude"] is False and sg["chair_signs"] is False and sg["qubit_count_is_key_length"] is False and sg["quantum_hardware_used"] is False
    assert "署名の欄(空・未署名)" in HTML and "議長(Claude)は署名しない" in HTML and "署名済み" not in HTML


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["table"][1].update(C=63), "recomputed"), (lambda s: s["table"].pop(), "recomputed"), (lambda s: s.update(digest_sha256="0" * 64), "digest"), (lambda s: s["statements"].append("x"), "digest"),
    (lambda s: s["signatures"].update(ed25519_holder="abcd"), "empty"), (lambda s: s["signatures"].update(signed_by_claude=True), "empty"), (lambda s: s["signatures"].update(quantum_hardware_used=True), "empty"),
    (lambda s: s["signatures"].update(qubit_count_is_key_length=True), "empty"), (lambda s: s.update(note="x"), "must state"), (lambda s: s.update(arbitrary_n="署名済み"), "banned"),
])
def test_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pm.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [(lambda h: h.replace("</body>", "<script>1</script></body>"), "pinned"), (lambda h: h.replace("署名の欄(空・未署名)", "署名の欄"), "knockout"), (lambda h: h.replace("<mask", "<g"), "knockout"), (lambda h: h.replace("<rect ", '<rect style="fill:red" ', 1), "pinned")])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pm.check(S, mut(HTML))
