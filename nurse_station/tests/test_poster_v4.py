import copy
import importlib.util
import json
import math
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("poster_v4", NS / "deck/poster_v4.py")
p4 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(p4)
S = json.loads((NS / "play/poster_v4.json").read_text(encoding="utf-8"))
HTML = (NS / "play/poster_v4.html").read_text(encoding="utf-8")


def test_valid_current_deterministic_and_code_drawn():
    assert p4.check(S, HTML) is True and HTML == p4.build_html(S) and "<image" not in HTML and 'style="' not in HTML and "<mask" in HTML


def test_simulator_gates_are_correct():
    s = p4.apply_h(p4.zero_state(1), 0)
    assert all(abs(abs(a) ** 2 - 0.5) < 1e-12 for a in s) and abs(p4.apply_h(s, 0)[0] - 1) < 1e-12                      # H then H is the identity
    assert p4.apply_x(p4.zero_state(2), 1)[2] == 1                                                                        # qubit k is bit k
    t = p4.apply_rzz(p4.apply_h(p4.apply_h(p4.zero_state(2), 0), 1), 0, 1, 1.234)
    assert abs(sum(abs(a) ** 2 for a in t) - 1) < 1e-12 and all(abs(abs(a) - 0.5) < 1e-12 for a in t)                       # a phase gate keeps the norm and the magnitudes
    w = p4.apply_h(p4.apply_h(p4.apply_rzz(p4.apply_h(p4.apply_h(p4.zero_state(2), 0), 1), 0, 1, math.pi), 0), 1)          # ZZ(pi) on |++> gives |11> up to phase
    assert abs(abs(w[3]) ** 2 - 1) < 1e-12


def test_sixteen_cards_are_recomputed_normalised_and_read_back_their_own_number_and_factorise_per_pair():
    assert len(S["cards"]) == 16 and all(c == p4.card_summary(c["card"]) for c in S["cards"]) and all(c["norm"] == 1.0 and c["card_number_read_back"] == c["card"] for c in S["cards"])
    st = p4.card_state(7)
    probs = {}
    for i, a in enumerate(st):
        if i >> 8 == 7:
            probs[i & 255] = abs(a) ** 2
    pair = lambda k: {(x, y): sum(p for i, p in probs.items() if (i >> k & 1) == x and (i >> (4 + k) & 1) == y) for x in (0, 1) for y in (0, 1)}
    pk = [pair(k) for k in range(4)]
    for i, p in probs.items():                                                                                           # the joint equals the product of the four pairs
        prod = 1.0
        for k in range(4):
            prod *= pk[k][(i >> k & 1, i >> (4 + k) & 1)]
        assert abs(p - prod) < 1e-9


def test_eight_spins_give_256_and_the_large_circuit_is_a_layout_plan_only():
    assert S["spin_design"]["configurations"] == 2 ** S["spin_design"]["spins"] == 256 and S["spin_design"]["medical_meaning"] is False
    b = S["large_circuit_plan"]
    assert b["cards"] * b["qubits_per_card"] == b["total_qubits"] == 768 >= 750 and not b["built"] and not b["run_on_hardware"] and not b["classical_simulation_possible"] and not b["hardware_access_of_claude"]
    assert "実機では動かしていません" in HTML and "計画のみ" in HTML and "IBM" not in HTML


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["cards"][3]["top3"][0].update(p=0.5), "does not match"), (lambda s: s["cards"].pop(), "sixteen"), (lambda s: s["large_circuit_plan"].update(built=True), "layout plan only"), (lambda s: s["large_circuit_plan"].update(total_qubits=700), "layout plan only"),
    (lambda s: s["large_circuit_plan"].update(run_on_hardware=True), "layout plan only"), (lambda s: s["large_circuit_plan"].update(hardware_access_of_claude=True), "layout plan only"), (lambda s: s["spin_design"].update(configurations=128), "eight spins"),
    (lambda s: s["spin_design"].update(medical_meaning=True), "eight spins"), (lambda s: s["roadmap"][4].update(status="済み"), "honest"), (lambda s: s["roadmap"].pop(), "honest"), (lambda s: s["owner_image"].update(stored=True), "neither stored"),
    (lambda s: s["owner_image"].update(body_used=True), "neither stored"), (lambda s: s.update(note="x"), "must state"), (lambda s: s["roadmap"][0].update(note="今すぐ"), "banned"),
])
def test_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        p4.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [(lambda h: h.replace("</body>", "<script>1</script></body>"), "pinned"), (lambda h: h.replace("実機では動かしていません", ""), "knockout"), (lambda h: h.replace("<mask", "<g"), "knockout"), (lambda h: h.replace("<rect ", '<rect style="fill:red" ', 1), "pinned")])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        p4.check(S, mut(HTML))
