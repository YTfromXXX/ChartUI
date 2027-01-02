#!/usr/bin/env python3
"""Builds play/ios_release_plan.json: the PREPARATION for distributing the Sonnet Browser on iOS and the backend plan. Nothing is submitted, deployed, signed or published here; Claude has no Apple or cloud account and no keys.
Contents: the owner's decisions as told (adults only, front end first, iOS only, 1,500 yen); the age stance (the rating does not unlock sexual content, which stays out); App Store metadata DRAFTS within the usual length limits; privacy and review notes; the core premise for art and music scenes; a glossary of the symbols used; the evidence layer for personas; the '=' placement of fairies in mixed reality with coordinates; an automation ladder for reducing Keynote and Blender work; the backend (an AWS template that lints clean, a Google Cloud runbook not yet validated, and a note that AWS Marketplace is not an iOS sales channel); and Claude's position relative to Anthropic. Standard library only.

  python deck/ios_release_plan.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
LIMITS = {"name": 30, "subtitle": 30, "promotional_text": 170, "keywords": 100, "description": 4000}


def mr_equals(rows=2, per_row=5, spacing_m=0.30, row_gap_m=0.40, eye_height_m=1.5, distance_m=2.0):
    """Two equal rows of faceless fairy silhouettes, centred on the viewer's line of sight, read as '='. Coordinates in metres: x right, y up, z in front (negative)."""
    xs = [round((i - (per_row - 1) / 2) * spacing_m, 3) for i in range(per_row)]
    ys = [round(eye_height_m + (row_gap_m / 2) * (1 if r == 0 else -1), 3) for r in range(rows)]
    return {"symbol": "=", "rows": rows, "per_row": per_row, "fairies": [{"row": r, "x": x, "y": ys[r], "z": -distance_m} for r in range(rows) for x in xs], "spacing_m": spacing_m, "row_gap_m": row_gap_m, "viewer_distance_m": distance_m,
            "row_length_m": round(xs[-1] - xs[0], 3), "centre": {"x": round(sum(xs) / len(xs), 3), "y": round(sum(ys) / len(ys), 3)}, "faces": "none (silhouettes)", "comfort": "a distance of 2 m and no flashing or fast motion; an audio description is offered", "tested_on_a_device": False}


SYMBOLS = [("=", "同じ。左と右(上と下)が、等しいこと。MR では、同じ長さの2本の列で置く"), ("⌈x⌉", "x 以上で、いちばん小さい整数(切り上げ)"), ("∀", "すべての、どの…でも"), ("∈ ℕ", "自然数(1, 2, 3 …)の仲間である"), ("⇔", "たがいに同じ意味(必要十分)"), ("12 | n", "n は、12 で割り切れる"),
           ("+ と −", "蛇は +、木は −。向かい合う 2 つの向き"), ("010 と 101", "花と髪。0 と 1 を入れ替えた、たがいの補数"), ("2^n", "2 を n 回かけた数。量子ビットが n 個のときの状態の数"), ("Σ", "たし算の合計")]


def build():
    meta = {"name": "Sonnet Browser", "subtitle": "ことばで探し、ことばで学ぶ", "promotional_text": "静かな画面で、ことばを選び、ことばで探す。急がせず、休んでもかまいません。",
            "keywords": "検索,ブラウザ,学び,ことば,静か,タロット,美容,読み物", "description": "Sonnet Browser は、静かに検索して、ゆっくり学ぶためのブラウザです。\n\n・検索エンジンを選べます(計画)\n・3 枚のカードを選ぶ、娯楽のタロット(計画)\n・急がせる表示は、ありません。休んでもかまいません\n\n(この説明は、下書きです。実装したものだけを、提出の前に確認して書き直します。)"}
    return {"format": "ios-release-plan/1", "isProvisional": True,
            "note": "PREPARATION ONLY. Nothing is submitted, deployed, signed or published, and Claude has no Apple or cloud account and no keys. The store rules and limits are general knowledge and unverified; the owner checks the current rules before submitting. No key, token, account number or address is stored. No pressure.",
            "owner_decisions_as_told": {"age": "R-18 (adults only)", "platform": "iOS only", "price_incl_tax_yen": 1500, "priority": "front-end design first", "backend": ["Google Cloud", "AWS"], "computer_use": "under consideration for iOS and Mac", "goal": "reduce the owner's hand work in Keynote and Blender"},
            "age_stance": {"owner_decision": "adults only", "apple_mapping": "the highest tier (18+; earlier named 17+), general knowledge, verify in App Store Connect", "rating_unlocks_sexual_content": False, "sexual_content_in_app": False, "reason": "overtly sexual material is not accepted on the App Store whatever the rating, and the project keeps sexualized imagery out; 'radical' means strong thought and expression, not sexual or violent exploitation", "browser_note": "a browser with open web access is answered as such in the age questionnaire"},
            "store_metadata_draft": {"language": "ja", "fields": meta, "limits": LIMITS, "is_draft": True, "rewrite_before_submitting": True},
            "privacy_draft": {"collected_by_app": "nothing is collected by the app itself (plan)", "search_queries": "a query goes to the search engine the user chooses, which has its own policy; this must be stated", "accounts": "no sign-in", "tracking": False, "statement_to_write": True},
            "review_notes_draft": ["タロットは娯楽で、助言ではない", "サインインなし。デモのアカウントは不要", "AWS など、クラウドの鍵は、アプリに入っていない", "成人向けの年齢指定だが、性的な表現はない"],
            "core_premise": {"statement": ["見えないものを、見える形で決めつけない", "ことばで決める。絵は、コードで描く", "急がせない。休んでよい"], "for_art_and_music_scenes": "a calm, adult, curated space whose edge is intellectual and aesthetic, so that it can sit inside a radical scene without borrowing sexual or violent shock", "front_end_first": True},
            "symbol_glossary": [{"symbol": s, "plain": p} for s, p in SYMBOLS],
            "persona_evidence_layer": {"rules": ["実在の事実にふれる台詞は、出典の種類と、確かさ(報告・確認・想像)を添える", "出典を開いていないものは、報告のままにする(確認にしない)", "人物の視点(立場)を、台詞の前に、一行で宣言する", "長い文で押さず、短く、段階を踏む(息切れを防ぐ)", "実在の人物を話し手にしない"], "ledger": "docs/research/venetian_solitaire_ledger.json"},
            "mr_equals": mr_equals(),
            "automation_ladder": [["1", "スクリプトで行う(python-pptx、Blender の Python、Keynote の自動化)。いちばん確実で、やり直せる"], ["2", "Mac につないだ Claude Code で、プロジェクトの作業をする(許可は、その Mac の規則に従う)"], ["3", "Computer use は、最後の手段。画面を見て操作するので、遅く、許可の確認が多く、ログインや支払いの画面は、任せない"]],
            "engagement_rules": ["写真を重ねる画像の層(Python)は、オーナー自身のものか、許諾のある写真だけを使う", "引き込む、は、期限、連続記録、残りわずか、の圧力でしない。好奇心と、静けさでする", "毎回、休む選択肢を出す"],
            "backend": {"aws": {"template": "backend/aws/static_hosting.cfn.yaml", "what": "private S3 behind CloudFront, read-only, security headers", "linted": True, "deployed": False, "owner_deploys_with_own_account": True},
                        "google_cloud": {"validated": False, "deployed": False, "runbook": ["プロジェクトを、オーナーの口座で作り、課金の上限(予算の通知)を設定する", "Cloud Storage のバケットを、均一なバケットレベルのアクセスで、東京のリージョンに作る", "署名済みのファイルと、ハッシュの一覧を、アップロードする", "読み取り専用で配る(ロードバランサのバックエンドバケット + CDN)", "鍵は、リポジトリにもアプリにも入れない"]},
                        "aws_marketplace": "AWS Marketplace is a channel for software sold to AWS customers, not for selling an iOS app; the App Store is the channel for the app. It could be considered later for a B2B product such as the developer tool.", "quantum_runs_are_backend_of_the_app": False},
            "anthropic_position": {"claude_is": "a model made by Anthropic, used here as an assistant", "speaks_for_anthropic": False, "has_inside_knowledge_of_funding_or_leadership_decisions": False, "affiliation_claimed": False, "project_is": "an independent personal project", "named_real_persons": "reported by the owner only (for example a prompt-tuning role); not verified; not used as speakers"},
            "statuses": {"submitted_to_app_store": False, "deployed_to_aws": False, "deployed_to_google_cloud": False, "signed": False, "published": False, "tested_on_a_device": False}}


def check(d):
    m = d["store_metadata_draft"]["fields"]
    for k, lim in LIMITS.items():
        if len(m[k]) > lim:
            raise ValueError("%s is over %d characters" % (k, lim))
    mr = d["mr_equals"]
    fs = mr["fairies"]
    rows = {r: sorted(f["x"] for f in fs if f["row"] == r) for r in (0, 1)}
    if rows[0] != rows[1] or len(fs) != mr["rows"] * mr["per_row"] or abs(sum(f["x"] for f in fs)) > 1e-9 or abs(sum(f["y"] for f in fs) / len(fs) - 1.5) > 1e-9 or mr["tested_on_a_device"] is not False or mr["viewer_distance_m"] < 1.0:
        raise ValueError("the two rows of the '=' must be equal, centred and comfortable")
    return True


if __name__ == "__main__":
    d = build()
    check(d)
    (HERE / "play/ios_release_plan.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote play/ios_release_plan.json")
