from ppc_sdk import sigma2
from datasets.teaching_corpus import whitepaper as w


def test_draft_until_two_distinct_signers():
    b = w.make_bundle("t", "body")
    assert w.status(b)["status"] == "draft"
    k1, k2 = sigma2.generate(), sigma2.generate()
    b = w.sign(b, k1)
    assert w.status(b)["status"] == "draft"
    b = w.sign(b, k2)
    assert w.status(b)["status"] == "dual_signed" and len(w.status(b)["signers"]) == 2
    b["text"] += "!"
    assert w.status(b)["status"] == "draft"


def test_handover_needs_both_holders():
    old, new = sigma2.generate(), sigma2.generate()
    po, pn = sigma2._b64(old.public), sigma2._b64(new.public)
    m = w.handover_message("white-paper-frame", po, pn, "to the next holder")
    so, sn = w.sign_handover(m, old), w.sign_handover(m, new)
    assert w.verify_handover(m, so, sn, po, pn)
    assert not w.verify_handover(m, so, so, po, pn)          # outgoing signed twice
    other = w.handover_message("white-paper-frame", po, pn, "different note")
    assert not w.verify_handover(other, so, sn, po, pn)      # signatures do not carry to another statement
    assert not w.verify_handover(m, so, sn, po, po)          # no hand-over to oneself


def test_module_never_touches_private_halves():
    import inspect
    src = inspect.getsource(w)
    assert "private" not in src.lower().replace("a private key is never", "")
