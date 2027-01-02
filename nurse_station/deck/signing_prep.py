#!/usr/bin/env python3
"""Builds play/signing_prep.json: preparation for the owner's OWN signing visit. Two machines named by the owner (tleibniz_OS 756 qubits, lenia_OS 744 qubits; owner-reported, unverified); an AWS venue; what is signed (the hash of the deliverable list and the hash of an evidence bundle, never 'it works'); a preflight checklist with honest statuses; security items; and the annealing arrangement with flower (010) and hair (101) extended to the snake [+ABCD] / tree [-ABCD] spins, checked by exhaustive enumeration of all 256 configurations. Claude neither signs nor goes to AWS. Standard library only.

  python deck/signing_prep.py"""
import itertools
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent


def C(n):
    return -(-n // 12)


def machine(name, n, previously=None):
    return {"name": name, "previously_recorded_as": previously, "spelling_confirmed_by_owner": True, "qubits": n, "owner_reported": True, "verified_by_claude": False, "cards_of_12": C(n), "spare": 12 * C(n) - n, "digits_of_states_2_pow_n": len(str(2 ** n)), "classical_simulation_possible": False}


def energy(bits):
    """H = sum over letters k of s_k * t_k, snake s_k = (-1)**bit(k) (sign +), tree t_k = (-1)**bit(4+k) (sign -). bits: 8 characters, snake ABCD then tree ABCD."""
    return sum((1 if bits[k] == "0" else -1) * (1 if bits[4 + k] == "0" else -1) for k in range(4))


def annealing():
    hist = {}
    ground = []
    for tup in itertools.product("01", repeat=8):
        b = "".join(tup)
        e = energy(b)
        hist[e] = hist.get(e, 0) + 1
        if e == -4:
            ground.append(b)
    flower, hair = "010", "101"
    snake, tree = "0101", "1010"
    return {"configurations": 256, "energy_histogram": {str(k): hist[k] for k in sorted(hist)}, "ground_energy": -4, "ground_states": len(ground),
            "flower": flower, "hair": hair, "flower_xor_hair": format(int(flower, 2) ^ int(hair, 2), "03b"), "hamming_distance": sum(a != b for a, b in zip(flower, hair)),
            "extension": {"snake_ABCD": snake, "tree_ABCD": tree, "rule": "the 3-bit flower 010 is extended to the four letters as 0101 on the snake; its complement hair 101 as 1010 on the tree", "pairs_anti_aligned": all(snake[k] != tree[k] for k in range(4)),
                          "configuration": snake + tree, "energy": energy(snake + tree), "is_a_ground_state": snake + tree in ground},
            "method": "exhaustive enumeration on a classical machine; no annealer was used"}


CHECKLIST = [
    ("P1", "2機(tleibniz_OS 756、lenia_OS 744)の存在と仕様を、オーナーが確認して、文書にする", "未(オーナーが説明する。私は確かめていない)"),
    ("P2", "AWS の口座・権限を、最小の権限と多要素認証で整える", "未(オーナー)"),
    ("P3", "署名する対象を決める: 成果物の一覧の要約と、実行記録の要約", "済み(対象の定義のみ)"),
    ("P4", "実行記録(ログ)の取り方と、その要約の計算方法を決める", "未"),
    ("P5", "鍵の保管(オフライン、または管理されたサービス)。鍵は私に渡さない", "未(オーナー)"),
    ("P6", "受け取る側の検証の手順を書く", "済み(下の手順)"),
    ("P7", "アニーリング配列の設定を凍結して、その要約を記録する", "済み(設定の定義のみ)"),
    ("P8", "二人確認(保有者と、もう一人)", "未(提案)"),
    ("P9", "鍵の漏えいに備えた、失効の手順", "未"),
    ("P10", "利用料の上限を、事前に決める(自己負担)", "未(オーナー)"),
    ("P11", "AWS と各装置の利用条件を確認する", "未(オーナー)"),
    ("P12", "署名の日時を記録する", "未(署名のとき)"),
]

SECURITY = [
    "鍵、トークン、メールアドレス、契約番号(CRN の値)を、ファイル、会話、リポジトリに入れない",
    "署名の鍵は、保有者が持つ。議長(Claude)は署名しない。Luna-6 も署名しない",
    "署名するのは、見たものの要約だけ。『動いた』という言葉には、署名しない(実行記録の要約に署名する)",
    "秘密は保存せず、要約(ハッシュ)だけを保存する(Sig2 の仕様と同じ考え方)",
    "設定を凍結して、署名の後に変えない。変えたら、新しい要約に、新しい署名",
    "最小の権限、多要素認証、二人確認を、提案として置く",
    "試行の回数や頻度に上限を置く(総当たりを防ぐ)",
    "署名の日時と、受け取り側の再計算の結果を、記録する",
    "鍵の漏えいに備えて、失効の手順と、古い署名の扱いを決める",
    "量子ビット数は、鍵の長さではない。量子の装置で署名する、とは書かない",
]

VERIFY_STEPS = ["受け取った成果物のSHA-256を再計算する", "一覧の要約を再計算して、署名された要約と比べる", "保有者の公開鍵で、署名を検証する(鍵は、保有者から別の道で受け取る)", "実行記録の要約を再計算して、署名された要約と比べる", "一つでも合わなければ、使わない"]


def build():
    return {"format": "signing-prep/1", "isProvisional": True,
            "note": "Preparation only. Claude neither signs nor goes to AWS and has not verified the two machines, which the owner names and reports. The signature slots are empty and the holder's own key is used later. The distribution of the inventory list (the botanical CRN identity file) and the memory cards is the owner's declared intention with the place and date left as {あとで記載}; it is a record of intent, not a legal promise and not a promise made by Claude. No key, token, address or contract number is stored here.",
            "machines": [machine("tleibniz_OS", 756, "thelm_Leibniz_OS"), machine("lenia_OS", 744)],
            "venue": {"name": "AWS", "device_attached_note": "owner-reported: a benchmark-list device for AI models is attached; not verified", "claude_can_go": False, "claude_has_aws_access": False},
            "what_is_signed": {"items": ["the SHA-256 of the deliverable list (play/sonnet_browser_manifest.json)", "the SHA-256 of an evidence bundle of the run logs"], "not_signed": "the words 'it works' or any claim about qubit count", "signer": "the holder, with their own key", "signed_by_claude": False, "signatures": {"deliverable_list": None, "evidence_bundle": None}},
            "distribution_intent": {"items": ["在庫リスト(ボタニカルCRNファイル)", "メモリーカード(12量子ビットのカード)"], "where_and_when": "{あとで記載}", "declared_by": "the owner", "legal_promise": False, "promise_made_by_claude": False, "crn_note": "CRN here is an identity label such as BOTANICAL:CRN:...; no real contract number is stored"},
            "annealing": annealing(), "checklist": [{"id": i, "item": t, "status": s} for i, t, s in CHECKLIST], "security": SECURITY, "receiver_verification": VERIFY_STEPS}


if __name__ == "__main__":
    (HERE / "play/signing_prep.json").write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote play/signing_prep.json")
