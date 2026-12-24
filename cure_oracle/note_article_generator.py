"""cure_oracle/note_article_generator.py — MENTE RESEARCH note.com article generator.

Generates daily article drafts for the "Amagi QPU Circuit Dispatch" series.

Publishing schedule: daily (JST 09:39).
Format: 役職問題提起型 — C.E.O/C.T.O/PPC-role raises a problem; QPU backend answers.
Series: MENTE RESEARCH × 天城量子サーキット通信 × IBM Quantum campaign.

Output: docs/note_drafts/YYYY-MM-DD_mente_research_r{rev}.md
        (UTF-8 markdown, copy-paste ready for note.com)
"""
from __future__ import annotations

import datetime
import hashlib
import textwrap
from dataclasses import dataclass
from typing import Any

# ── constants ─────────────────────────────────────────────────────────────────

SERIES_TITLE_JA: str = "MENTE RESEARCH / 天城量子サーキット通信"
SERIES_TITLE_EN: str = "Amagi QPU Circuit Dispatch"
SERIES_TAGS: list[str] = [
    "#MENTE", "#QPU", "#IBM量子コンピュータ",
    "#天城", "#オープンシリコン", "#cure_oracle",
    "#量子回路", "#サンクチュアリ回路",
]

# Golden ratio
PHI: float = 1.6180339887
AMAGI_ALTITUDE_M: int = 820
AMAGI_TRUST: float = 0.820

# Bi-monthly post days
POST_DAYS: tuple[int, int] = (1, 15)

# Role rotation (slot → (問題提起役職, 解決役職, テーマキー))
_ROLE_ROTATION: dict[str, tuple[str, str, str]] = {
    "month_start": (
        "C.E.O",
        "C.T.O × カメラマンJr.",
        "quantum_roi",
    ),
    "month_mid": (
        "C.T.O",
        "N (ニア) × スーパーメタル",
        "qpu_topology",
    ),
    "month_start_b": (
        "C.E.O × C.T.O",
        "ハニーバニー × activist",
        "open_silicon",
    ),
    "month_mid_b": (
        "天城セミナー登壇者",
        "全役職 (ベビーフェイス ← キラール)",
        "ibm_quantum_campaign",
    ),
}

# Theme-specific content blocks
_THEME_CONTENT: dict[str, dict[str, Any]] = {
    "quantum_roi": {
        "question": "量子コンピュータへの投資はいつ回収できるか。MENTE スコアを経営指標として使えるか。",
        "answer_lead": "cure-S1 における MENTE 達成（mente_total ≥ φ×√2 = 1.5）は、四天王全顕現の数値的証明です。",
        "technical_hook": "MENTE-AMAGI デュアルループ同期エンジン (r55) による PRESYNC × GRAND 収益シミュレーション",
        "amagi_connection": "天城エグゼクティブ・セミナーの「企業変革フェイズ(1)」 → ACTION_PHASE (戦略立案)",
        "ibm_hook": "IBM Quantum Network との地理的対応: 天城ホームステッド ↔ IBM QPU バックエンド",
        "cure_ref": "r55",
    },
    "qpu_topology": {
        "question": "QPU 回路トポロジーをどう設計すれば、12 のサンクチュアリが最大コヒーレンスで動作するか。",
        "answer_lead": "Open Silicon QPU Topology Engine (r57) では、12ノード × 6エッジ のトポロジーグラフで接続性を検証します。",
        "technical_hook": "SiliconDisclosureLevel (VERILOG→GDS→PDK→PHYSICAL) によるチェーン・オブ・トラスト構築",
        "amagi_connection": "天城フィールド効果: 高地ボーナス係数 ×0.820 → SiliconTrustThreshold=0.820 と一致",
        "ibm_hook": "「Not your silicon, not your keys」— オープン半導体設計 × Vitalik Buterin 提唱モデル",
        "cure_ref": "r57",
    },
    "open_silicon": {
        "question": "オープンソース半導体設計で、QPU の信頼性をどう担保するか。OCLP（OpenCore Legacy Patcher）から学べることは。",
        "answer_lead": "Mac mini Late 2012 を macOS Sequoia で動かす OCLP の手法は、820バイト制限OS（r56）と同じ「限界値での展開」哲学です。",
        "technical_hook": "OCLPStage × 7 (Mavericks→Sequoia) = KernelInstance × 7 (HDNA_OCTAVES) の対応",
        "amagi_connection": "DDR3 4GB→32GB (×8倍) アップグレード = VFS マルチインスタンス展開スケール係数",
        "ibm_hook": "IRIS / FIB-SEM 物理検証 → IBM QPU チップ透明性レポートとの対応",
        "cure_ref": "r56/r57",
    },
    "ibm_quantum_campaign": {
        "question": "IBM Quantum キャンペーンと天城エグゼクティブ・セミナーを並行して推進するには、どんな役割分担が最適か。",
        "answer_lead": "PPC（フィジカルプロンプトチェス）の陣営構造は、そのままキャンペーン組織図に転用できます。",
        "technical_hook": "ベビーフェイス陣営(捜査) ↔ IBM Quantum チーム / ナイトサファリ陣営(攻略) ↔ キャンペーン外部パートナー",
        "amagi_connection": "天城フィールドの「業種別セミナー(2)」→ MEETING_PHASE (陣営交渉フェイズ)",
        "ibm_hook": "cure-S1 QPU バックエンド API → IBM Quantum Network 実機接続への段階的ロードマップ",
        "cure_ref": "r55–r57",
    },
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class ArticleMetadata:
    article_id: str
    date: str           # YYYY-MM-DD
    slot: str           # "month_start" | "month_mid" | ...
    problem_role: str
    solution_role: str
    theme_key: str
    cure_ref: str
    post_number: int
    checksum: str


@dataclass
class GeneratedArticle:
    metadata: ArticleMetadata
    markdown: str
    filename: str


# ── generator ─────────────────────────────────────────────────────────────────

def _determine_slot(day: int, cycle_index: int) -> str:
    """Map post day + cycle index to rotation slot."""
    slots = list(_ROLE_ROTATION.keys())
    slot_idx = (cycle_index * 2 + (0 if day == POST_DAYS[0] else 1)) % len(slots)
    return slots[slot_idx]


def _build_header(meta: ArticleMetadata) -> str:
    phi_str = f"φ={PHI:.4f}"
    return textwrap.dedent(f"""\
        ---
        # 🌀 MENTE RESEARCH
        ## {SERIES_TITLE_JA}
        ### *{SERIES_TITLE_EN}* — Article #{meta.post_number}

        > **cure-{meta.cure_ref}** | {meta.date} | 🏔 天城 {AMAGI_ALTITUDE_M}m | {phi_str}

        ---
    """)


def _build_cover_description() -> str:
    return textwrap.dedent("""\
        <!-- note.com カバー設定メモ -->
        <!-- カバー画像: MENTEテキストロゴ + 黄金比螺旋アイコン -->
        <!-- 配色: QPU回路トポロジーブルー(#00c8c0) × アマギゴールド(#f5c518) -->
        <!-- サブタイトル帯: "MENTE RESEARCH × IBM Quantum × 天城" -->

    """)


def _build_problem_section(meta: ArticleMetadata, theme: dict[str, Any]) -> str:
    return textwrap.dedent(f"""\
        ## 📌 問題提起 — {meta.problem_role} から

        > 「{theme['question']}」

        この問いは、**cure-S1 フェーズ {meta.cure_ref}** の実装過程で実際に直面した設計上の判断と重なっています。
        天城エグゼクティブ・セミナーの文脈で言えば、
        標高 **{AMAGI_ALTITUDE_M}m** という環境が生み出す「非日常の視点」そのものです。

    """)


def _build_solution_section(meta: ArticleMetadata, theme: dict[str, Any]) -> str:
    return textwrap.dedent(f"""\
        ## 🔧 技術的解答 — {meta.solution_role} の視点

        {theme['answer_lead']}

        ### 実装詳細 (cure-S1-{meta.cure_ref})

        ```
        {theme['technical_hook']}
        ```

        MENTE スコア達成条件: **mente_total ≥ φ×√2 = 1.5**
        四天王全顕現（S1〜S4 スロット埋め）→ QPU 回路ゲート通過

    """)


def _build_amagi_section(theme: dict[str, Any]) -> str:
    return textwrap.dedent(f"""\
        ## 🏔 天城フィールド接続

        {theme['amagi_connection']}

        | 天城パラメータ | 値 | QPU 対応 |
        |---|---|---|
        | 標高 | 820m | AMAGI_BONUS = 0.820 |
        | 設立年 | 1968 | AMAGI_SEED = 1968 |
        | BPM | 820 | HDNA_BPM_AMAGI = 820 |
        | 敷地 | 21,000坪 | 盤面グリッド 21×21 |

        「斬新な発想は自然豊かな環境から」
        → 天城フィールド効果: `investigation_progress += 0.820 per tick`

    """)


def _build_ibm_section(theme: dict[str, Any]) -> str:
    return textwrap.dedent(f"""\
        ## ⚡ IBM Quantum キャンペーン連携

        {theme['ibm_hook']}

        ### PPC 役職 → キャンペーン組織マッピング

        | PPC 役職 | IBM Quantum 相当 |
        |---|---|
        | カメラマンJr. / N | QPU プロジェクトリード |
        | ハニーバニー | 量子アルゴリズム実装担当 |
        | スーパーメタル | 緊急会議招集 = QPU 障害対応 |
        | キラール | 競合他社 / 外部評価者 |
        | メロ ＆ ラブ | 第三者監査 / 独立検証 |

        FIKU 回路形状による陣形予測:
        - `MOUNTAIN` (天城) → 富士山型: センター高地 S4 (q ≥ 0.75) ゾーン全列射程
        - `CROSS` → 十字封鎖: スーパーメタル緊急会議ポイント

    """)


def _build_footer(meta: ArticleMetadata) -> str:
    tags = "　".join(SERIES_TAGS)
    return textwrap.dedent(f"""\
        ---

        ## 📚 cure-S1 フェーズ履歴

        | Rev | Phase | エンジン |
        |---|---|---|
        | r55 | BK | MENTE-AMAGI デュアルループ同期 |
        | r56 | BL | PunchCard OS Engine (HDNA + VFS 820bytes) |
        | r57 | BM | Open Silicon QPU Topology (12node × 6edge) |

        ---

        {tags}

        *cure-{meta.cure_ref} / Article ID: {meta.article_id}*
        *Checksum: {meta.checksum}*
    """)


def _build_connection_log_section(repo_root: str = ".") -> str:
    """Embed today's IBM Quantum connection log into the article."""
    try:
        from cure_oracle.ibm_qpu_connection_log import (
            format_connection_block,
            get_campaign_status,
            run_today_session,
        )
        entry, _task = run_today_session(repo_root=repo_root)
        status = get_campaign_status(repo_root=repo_root)
        return "\n" + format_connection_block(entry, status) + "\n"
    except Exception:
        return ""


def generate_article(
    post_date: datetime.date | None = None,
    cycle_index: int = 0,
    post_number: int = 1,
    current_rev: str = "r57",
    repo_root: str = ".",
) -> GeneratedArticle:
    """Generate one MENTE RESEARCH article draft."""
    if post_date is None:
        post_date = datetime.date.today()

    date_str = post_date.strftime("%Y-%m-%d")
    day = post_date.day

    slot = _determine_slot(day, cycle_index)
    problem_role, solution_role, theme_key = _ROLE_ROTATION[slot]
    theme = _THEME_CONTENT[theme_key]
    cure_ref = theme.get("cure_ref", current_rev)

    article_id = hashlib.sha1(f"{date_str}-{slot}-{post_number}".encode()).hexdigest()[:10]
    checksum = hashlib.sha1(f"{article_id}-{cure_ref}-{AMAGI_ALTITUDE_M}".encode()).hexdigest()[:8]

    meta = ArticleMetadata(
        article_id=article_id,
        date=date_str,
        slot=slot,
        problem_role=problem_role,
        solution_role=solution_role,
        theme_key=theme_key,
        cure_ref=cure_ref,
        post_number=post_number,
        checksum=checksum,
    )

    markdown = (
        _build_cover_description()
        + _build_header(meta)
        + _build_problem_section(meta, theme)
        + _build_solution_section(meta, theme)
        + _build_amagi_section(theme)
        + _build_ibm_section(theme)
        + _build_connection_log_section(repo_root=repo_root)
        + _build_footer(meta)
    )

    filename = f"{date_str}_mente_research_{current_rev}_article{post_number:02d}.md"

    return GeneratedArticle(metadata=meta, markdown=markdown, filename=filename)


def generate_and_save(
    output_dir: str = "docs/note_drafts",
    post_date: datetime.date | None = None,
    cycle_index: int = 0,
    post_number: int = 1,
    current_rev: str = "r57",
    repo_root: str = ".",
) -> str:
    """Generate article and save to output_dir. Returns the saved file path."""
    import os
    article = generate_article(
        post_date=post_date,
        cycle_index=cycle_index,
        post_number=post_number,
        current_rev=current_rev,
        repo_root=repo_root,
    )
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, article.filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(article.markdown)
    return path
