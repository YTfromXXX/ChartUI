from ppc_sdk import sigma2
from datasets.teaching_corpus import freedom as f


def paper(text="a paper"):
    return {"text": text}


def test_two_distinct_signers_count_one_signer_does_not():
    k1, k2 = sigma2.generate(), sigma2.generate()
    p = f.sign_paper(paper(), k1)
    assert f.counts([], [p])["papers"] == 0
    p = f.sign_paper(p, k2)
    assert f.counts([], [p])["papers"] == 1
    assert len(f.valid_signers(p)) == 2


def test_same_key_twice_is_one_signer():
    k = sigma2.generate()
    p = f.sign_paper(f.sign_paper(paper(), k), k)
    assert f.counts([], [p])["papers"] == 0


def test_edited_text_invalidates_all_signatures():
    k1, k2 = sigma2.generate(), sigma2.generate()
    p = f.sign_paper(f.sign_paper(paper(), k1), k2)
    p["text"] = "changed"
    assert f.valid_signers(p) == set()
    assert f.counts([], [p])["papers"] == 0


def test_level_needs_all_four_and_reports_placeholders():
    entries = [{"kind": "exemplar", "text": "x" * 4000, "speakers": [{"name": "p%d" % i, "role": "fictional_person"}]} for i in range(3)]
    r = f.level(f.counts(entries, []))
    assert r["level"] == 1 and r["tiers_are_placeholders"] is True and "仮" in r["note"]
    assert f.level(f.counts([], []))["level"] == 0
