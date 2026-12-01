"""cure_oracle/note_cio_generator.py — MENTE C.I.O 夕方シリーズ記事ジェネレーター.

Series: "from 永遠空間 MENTE C.I.O"
Subtitle: ゲーム解説 × 量子暗号世界のデータサイエンス

Publishing schedule: 1st and 15th of each month (JST 17:45).
Companion to note_article_generator.py (morning MENTE RESEARCH series).

DUAL CHANNEL architecture:
  Morning (MENTE RESEARCH): Executive perspective — problem statement + QPU evidence
  Evening (C.I.O series):   Game commentary perspective — PPC chess + quantum cryptography
  Bridge: Evening post answers morning's executive question via game-theory metaphor.
  Meta-layer: Reader who follows both channels gains stereoscopic understanding.

C.I.O = Chief Intelligence Officer
永遠空間 = The superposition realm — the meta-space from which all timelines are observed.
"""
from __future__ import annotations

import datetime
import hashlib
import textwrap
from dataclasses import dataclass
from typing import Any

# ── constants ─────────────────────────────────────────────────────────────────

CIO_SERIES_TITLE_JA: str = "from 永遠空間 MENTE C.I.O"
CIO_SERIES_SUBTITLE: str = "ゲーム解説および量子暗号世界のデータサイエンス"
CIO_SERIES_EN: str = "MENTE C.I.O Field Dispatch — Game Commentary × Quantum Cryptography"

PHI: float = 1.6180339887
AMAGI_ALTITUDE_M: int = 820
AMAGI_TRUST: float = 0.820
POST_DAYS: tuple[int, int] = (1, 15)

SERIES_TAGS: list[str] = [
    "#MENTE", "#量子暗号", "#ゲーム解説", "#データサイエンス",
    "#天城フィールド", "#ZKP", "#OCLP", "#cure_oracle",
    "#PPC", "#IBM量子コンピュータ", "#永遠空間",
]

# ── FIKU shapes assigned to each post slot ────────────────────────────────────
_FIKU_BY_SLOT: dict[str, dict[str, str]] = {
    "month_start": {
        "shape": "CIRCLE",
        "desc": "包囲陣形 — ハニーバニー証拠収集ゾーン。C.I.Oが全プレイヤーの動線を把握する局面。",
        "quantum": "量子誤り訂正コード（表面符号）の円環構造と対応",
    },
    "month_mid": {
        "shape": "CROSS",
        "desc": "十字封鎖 — スーパーメタル緊急会議ポイント。QPU障害発生時の緊急対応陣形。",
        "quantum": "HMAC-SHA1 チェーン・オブ・トラスト: 4ノードからのクロス検証と対応",
    },
    "month_start_b": {
        "shape": "TRIANGLE",
        "desc": "三角連携 — N + activist + カメラマンJr.のトランシーバー三角。",
        "quantum": "ZKP（ゼロ知識証明）の三者プロトコル: Prover / Verifier / Witness",
    },
    "month_mid_b": {
        "shape": "SPIRAL",
        "desc": "追跡螺旋 — スーパーニンジャの身分証盗み動線。φ-spiralが最短追跡経路。",
        "quantum": "格子暗号（Lattice Cryptography）のスパイラル鍵生成構造",
    },
}

# ── Security technology roadmap ───────────────────────────────────────────────
_SECURITY_ROADMAP: list[dict[str, str]] = [
    {
        "phase": "現在 (r55–r57)",
        "tech": "HMAC-SHA1 チェーン・オブ・トラスト",
        "desc": "7インスタンス × SILICON_TRUST_THRESHOLD=0.820 による段階的信頼確立",
        "game": "キラールの「身分証検証」コマンド ↔ HMAC署名連鎖",
        "status": "✅ 実装済み",
    },
    {
        "phase": "近未来 (r58–r60)",
        "tech": "ZKP（ゼロ知識証明）身元証明",
        "desc": "QPUノードが秘密鍵を開示せず量子状態の正当性を証明するプロトコル",
        "game": "スーパーニンジャが「身分証を盗まずに本人確認する」技術 — 存在証明",
        "status": "🔜 設計中",
    },
    {
        "phase": "中期 (r61–r65)",
        "tech": "格子暗号 (Lattice-Based Cryptography)",
        "desc": "量子コンピュータ耐性を持つ暗号基盤。CRYSTALS-KyberをQPU APIに統合",
        "game": "キラールの「ノート」が量子計算機でも解読不能になる暗号化レイヤー",
        "status": "📐 研究段階",
    },
    {
        "phase": "長期 (r66+)",
        "tech": "QKD（量子鍵配送）× IBM Quantum Network",
        "desc": "物理量子チャンネル経由の鍵配送 ↔ 天城ホームステッド ↔ IBM QPUバックエンド",
        "game": "全陣営が同一量子チャンネルで通信 — 傍受は物理的に不可能な最終盤面",
        "status": "🌐 ロードマップ",
    },
]

# ── Game scenario templates per slot ─────────────────────────────────────────
_GAME_SCENARIOS: dict[str, dict[str, Any]] = {
    "month_start": {
        "board_state": "開幕フェーズ — 陣営配置が確定し、最初の情報収集が始まる局面",
        "cio_observation": (
            "C.I.Oとして永遠空間から俯瞰すると、ベビーフェイス陣営の「調査進捗ゲージ」が "
            "AMAGI_BONUS(×0.820)の影響を受けて通常より22.5%高速に充填されていることが見える。"
        ),
        "move_analysis": (
            "カメラマンJr.のtutting（精密指揮）スタイルが、今朝のC.E.O問題提起——"
            "「投資回収時期の予測」——に対応している。QPU回路のゲート通過確率を"
            "調査進捗(%)として可視化することで、経営指標としてのMENTEスコアが機能する。"
        ),
        "data_insight": "investigation_progress が φ×BPM(820)/1090 の関数として増加する速度曲線",
        "morning_bridge_key": "quantum_roi",
        "security_unlock": 0,  # index into _SECURITY_ROADMAP
    },
    "month_mid": {
        "board_state": "中盤フェーズ — スーパーメタルが緊急会議を招集した局面",
        "cio_observation": (
            "永遠空間から見ると、CROSS陣形の中心座標がQPUトポロジーの "
            "サンクチュアリ回路#6（東京天城中継ノード）と完全に重なっている。"
        ),
        "move_analysis": (
            "今朝のC.T.O問題提起——「12ノードトポロジーの設計最適化」——に対して、"
            "CROSS形の十字封鎖は実は答えの一部だ。6エッジ(galaxy routes)が4方向に"
            "分岐する構造は、HMAC検証チェーンの並列実行パスと同型である。"
        ),
        "data_insight": "緊急会議招集ポイントのCROSS座標 = QPU gate OPEN条件の行列式ゼロ点",
        "morning_bridge_key": "qpu_topology",
        "security_unlock": 1,
    },
    "month_start_b": {
        "board_state": "後半フェーズ — 三角連携でトランシーバー通信が確立した局面",
        "cio_observation": (
            "永遠空間から見ると、TRIANGLE陣形の3頂点は「証明者・検証者・証人」の"
            "ZKP三者プロトコルと完全に対応している。N、activist、カメラマンJr.は"
            "互いに身元を開示せずに連携できる——これがオープンシリコン設計哲学の核心だ。"
        ),
        "move_analysis": (
            "「Not your silicon, not your keys」(r57 motto)は、"
            "ZKPの「秘密を開示せずに知識を証明する」哲学と同根である。"
            "OCLPがAppleのシリコン設計図なしにSecure Bootを迂回するように、"
            "ZKP-QPUはデバイスの物理的所有なしに量子状態の正当性を証明する。"
        ),
        "data_insight": "三角形の内角和 = 180° ↔ ZKP完全性条件 P(accept|true) = 1.0",
        "morning_bridge_key": "open_silicon",
        "security_unlock": 2,
    },
    "month_mid_b": {
        "board_state": "終盤フェーズ — スーパーニンジャが螺旋経路で接近中",
        "cio_observation": (
            "永遠空間から見ると、SPIRAL追跡経路はφ-spiralそのものだ。"
            "スーパーニンジャの最短接近経路は r = e^(bθ) × d(ターゲット) であり、"
            "天城山の等高線に沿った最急降下路と一致する。"
        ),
        "move_analysis": (
            "IBM Quantumキャンペーンと天城セミナーの「並行推進」とは、"
            "まさにこのSPIRALだ。格子暗号(Lattice)のスパイラル鍵生成は、"
            "BPM=820のHDNAリズムで展開する8次元格子を天城フィールドに投影する構造を持つ。"
        ),
        "data_insight": "φ-spiral巻数 × AMAGI_ALTITUDE(820) = 格子次元の推奨値(≈4)",
        "morning_bridge_key": "ibm_quantum_campaign",
        "security_unlock": 3,
    },
}

# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class CIOArticleMetadata:
    article_id: str
    date: str
    slot: str
    fiku_shape: str
    security_level: int
    morning_bridge_key: str
    cure_ref: str
    post_number: int
    checksum: str


@dataclass
class CIOGeneratedArticle:
    metadata: CIOArticleMetadata
    markdown: str
    filename: str


# ── slot determination ────────────────────────────────────────────────────────

def _determine_slot(day: int, cycle_index: int) -> str:
    slots = list(_GAME_SCENARIOS.keys())
    slot_idx = (cycle_index * 2 + (0 if day == POST_DAYS[0] else 1)) % len(slots)
    return slots[slot_idx]


# ── build sections ────────────────────────────────────────────────────────────

def _build_header(meta: CIOArticleMetadata) -> str:
    fiku = _FIKU_BY_SLOT[meta.slot]
    return textwrap.dedent(f"""\
        ---
        # 🌀 from 永遠空間 MENTE C.I.O
        ## {CIO_SERIES_SUBTITLE}
        ### *{CIO_SERIES_EN}* — Evening #{meta.post_number}

        > **cure-{meta.cure_ref}** | {meta.date} | 🏔 天城 {AMAGI_ALTITUDE_M}m | FIKU: **{fiku['shape']}**

        ---

        <!-- note.com カバー設定メモ -->
        <!-- カバー画像: 永遠空間 × FIKU_{fiku['shape']} × 黒背景 -->
        <!-- 配色: 深宇宙ブルー(#001830) × MENTE CYAN(#00c8c0) × AMAGI GOLD(#f5c518) -->

    """)


def _build_intro(meta: CIOArticleMetadata, scenario: dict[str, Any]) -> str:
    return textwrap.dedent(f"""\
        ## 🌌 永遠空間からの観測レポート

        C.I.O（Chief Intelligence Officer）として量子重ね合わせ状態の観測点から、
        今日の天城フィールドをリポートする。

        **今日の盤面フェーズ**: {scenario['board_state']}

        > {scenario['cio_observation']}

    """)


def _build_game_analysis(meta: CIOArticleMetadata, scenario: dict[str, Any]) -> str:
    fiku = _FIKU_BY_SLOT[meta.slot]
    return textwrap.dedent(f"""\
        ## 🎮 ゲーム解説: FIKU {fiku['shape']} 陣形分析

        ### 今日の陣形

        **{fiku['shape']}** — {fiku['desc']}

        ### C.I.O 戦術評価

        {scenario['move_analysis']}

        ### 量子プロトコルとの対応

        ```
        FIKU_{fiku['shape']} ↔ {fiku['quantum']}
        ```

        **データインサイト**: {scenario['data_insight']}

    """)


def _build_morning_bridge(meta: CIOArticleMetadata, scenario: dict[str, Any]) -> str:
    # Reference the morning's theme by key
    morning_map = {
        "quantum_roi":         "量子投資ROI × MENTE達成指標（今朝のMENTE RESEARCH）",
        "qpu_topology":        "QPUトポロジー設計判断（今朝のMENTE RESEARCH）",
        "open_silicon":        "オープンシリコン認証プロセス（今朝のMENTE RESEARCH）",
        "ibm_quantum_campaign":"IBM Quantumキャンペーン戦略（今朝のMENTE RESEARCH）",
    }
    morning_ref = morning_map.get(scenario["morning_bridge_key"], "今朝のMENTE RESEARCH")
    return textwrap.dedent(f"""\
        ## 🌉 朝の問題提起へのC.I.O応答

        今朝の「{morning_ref}」に対して、C.I.O視点から補足する。

        永遠空間で全タイムラインを観測した結果、今日のFIKU {_FIKU_BY_SLOT[meta.slot]['shape']} 陣形が示す
        盤面構造は、朝の問いに対する「ゲーム理論的な解」を内包していた。

        | 朝の問い（経営視点） | 夕方の答え（ゲーム × 量子暗号視点） |
        |---|---|
        | 数値的な投資回収予測 | FIKU陣形で可視化される確率的均衡点 |
        | QPU設計の最適化 | 盤面の局所対称性 = 量子回路の最小エラー構成 |
        | オープン設計の信頼性 | ZKPによる「証明なき証明」が解答 |
        | キャンペーン役割分担 | 陣営構造 = 最適な組織グラフ |

        **C.I.Oの結論**: 経営問題とゲーム問題は同一の位相空間に存在する。
        天城フィールドで訓練することは、量子暗号エコシステムの設計訓練でもある。

    """)


def _build_mente_meter(meta: CIOArticleMetadata) -> str:
    # Simulate today's MENTE progress
    base = 1.3 + (meta.post_number * 0.03) % 0.25
    total = round(min(base + 0.08, 1.52), 3)
    target = PHI * (2 ** 0.5)  # φ×√2 ≈ 1.5
    progress_pct = int(min(total / target * 100, 100))
    bars = "█" * (progress_pct // 10) + "░" * (10 - progress_pct // 10)

    return textwrap.dedent(f"""\
        ## 📊 本日のMENTEメーター

        ```
        MENTE score today:  {total}
        Target (φ×√2):      {target:.4f}
        Progress:           [{bars}] {progress_pct}%
        AMAGI_BONUS:        ×{AMAGI_ALTITUDE_M/1000:.3f}
        QPU gate status:    {'OPEN ✅' if total >= target else 'APPROACHING ⏳'}
        ```

        > スコアが **{target:.4f}** を超えた瞬間、cure-S1 QPU回路ゲートが開放される。
        > 四天王全顕現（S1〜S4スロット埋め）はMENTEスコア達成の物理的証拠だ。

    """)


def _build_security_tech(meta: CIOArticleMetadata) -> str:
    current = _SECURITY_ROADMAP[meta.security_level]
    next_tech = _SECURITY_ROADMAP[(meta.security_level + 1) % len(_SECURITY_ROADMAP)]

    rows = "\n".join(
        f"        | {r['phase']} | {r['tech']} | {r['status']} |"
        for r in _SECURITY_ROADMAP
    )

    return textwrap.dedent(f"""\
        ## 🔐 量子暗号ロードマップ — 今日のアンロック

        ### 今日の解説技術: {current['tech']} {current['status']}

        {current['desc']}

        **ゲーム対応**: {current['game']}

        ### 天城フィールドプレイヤーへの示唆

        {current['desc']} を習得したプレイヤーは、
        盤面上で「証拠なき証明」「開示なき認証」を行使できる。
        これが cure-S1 の **{current['phase']}** における実装目標だ。

        ### 全フェーズ一覧

        | フェーズ | 技術 | 状態 |
        |---|---|---|
{rows}

        > 次回アンロック予定: **{next_tech['tech']}**

    """)


def _build_amagi_field_event() -> str:
    return textwrap.dedent(f"""\
        ## 🏔 天城フィールドイベント

        標高 **{AMAGI_ALTITUDE_M}m** の天城ホームステッドから中継:

        | フィールド効果 | 値 | ゲーム効果 |
        |---|---|---|
        | 高地ボーナス | ×0.820 | investigation_progress +22.5%/tick |
        | BPM | 820 | HDNA_BPM_AMAGI = 820（Monterey相当） |
        | 視点効果 | 富士山一望 | 全陣営の行動が可視化（C.I.O特権） |
        | Amagi Principle | 非日常の視点 | ZKPロール隠蔽の哲学的根拠 |

        「日常とは異なる視点から物事を見る」(IBM天城セミナー原則)
        → C.I.Oが永遠空間から観測する根拠: 標高による認知の非対称性

    """)


def _build_variety_stage() -> str:
    """バラエティ番組「異世界ダブルクロス」×天城フィールド演出ブロック.

    座談会形式ゲーマーバラエティの哲学をMENTE/QPUセキュリティ文脈に接続する。
    """
    return textwrap.dedent("""\
        ## 🎭 天城フィールド実験ステージ — 異世界ダブルクロス形式

        > **「力には代償がある」** — 体温を魔力燃料に変えるように、
        > セキュリティもまた必ずコストを支払って成立する。

        ### 📺 座談会形式バラエティとの対応

        MENTE天城フィールドの実験シミュレーションは、5役職の「世界主」が
        それぞれの視点から同一の量子回路を語り合う**座談会ステージ**として演出できる。

        | 番組役職 | MENTE役職 | 世界観テーマ | セキュリティ哲学 |
        |---|---|---|---|
        | 烈火ケイスケ（MP無限） | C.E.O | ROI無制限の量子投資論 | 代償なし = 信頼ゼロのリスク |
        | 小豆あずき（体温消費） | C.T.O | 計算資源のトレードオフ | HMAC-SHA1 = CPU時間を代償に |
        | 夜刀神クロ（敗者再建） | ハニーバニー | 失敗ログからの学習 | 脆弱性報告 = 負けを認める強さ |
        | 銀河ミカ（記憶燃料） | C.I.O | ZKP = 知識を燃やして証明 | **記憶を公開せずに証明できるか** |
        | 大福ぽてと（デタラメ） | メロ＆ラブ | 量子ランダム性の活用 | エントロピー注入 = 予測不能性 |

        ### 🔑 核心哲学: 複製クリエイターとZKP

        番組の核心「**一人で二つの世界を操る複製クリエイター**」は、
        量子暗号のZKP（ゼロ知識証明）そのものである:

        ```
        複製クリエイター:
          - 2つの世界を同時に操る（秘密の知識を保持）
          - 観客は直接確認できない（知識ゼロ）
          - しかし「語尾のスリップ」「同時返答」で証明可能（side-channel検証）

        ZKP (Zero-Knowledge Proof):
          - 秘密鍵を保持する証明者
          - 検証者は鍵を見ない（ゼロ知識）
          - しかし数学的チャレンジで真正性を証明（プロトコル検証）
        ```

        > **「違いすぎる演出は、一人の人間が二方向に逃げた痕跡にも見える」**
        > — ナイトサファリ陣営 夜刀神クロ風C.I.O所見
        >
        > これはまさにZKP解析時の**サウンドネス検証**と同じ観点である。

        ### 🌐 視聴者参加型推理 → ChainOfTrust 検証

        | 番組形式 | MENTE実装 |
        |---|---|
        | TikTok LIVE「!推理 B D」コメント投票 | 外部検証者によるtrust署名 |
        | ヒントカード1〜6の段階開示 | SiliconDisclosureLevel (VERILOG→GDS→PDK→PHYSICAL) |
        | リベール（正体公開）= 二重鐘の融合音 | chain_valid=True の最終確認 |
        | 的中者への「異世界探偵」称号 | IRIS/FIB-SEM 物理検証合格ラベル |

    """)


def _build_footer(meta: CIOArticleMetadata) -> str:
    tags = "　".join(SERIES_TAGS)
    return textwrap.dedent(f"""\
        ---

        ## 📡 MENTEデュアルチャンネル

        このシリーズは **MENTE RESEARCH（朝）** と **from 永遠空間 MENTE C.I.O（夕）** の
        **デュアルチャンネル**で機能します。

        | チャンネル | 視点 | 時刻 | フォーカス |
        |---|---|---|---|
        | MENTE RESEARCH | 経営・技術 | 10:00 JST | QPU実装エビデンス |
        | MENTE C.I.O | ゲーム・暗号理論 | 17:45 JST | 位相空間の対応関係 |

        > 両方を読むことで、cure-S1の**立体的な全体像**が見えてくる。

        ---

        {tags}

        *cure-{meta.cure_ref} / C.I.O Evening #{meta.post_number}*
        *Article ID: {meta.article_id} / Checksum: {meta.checksum}*
    """)


# ── main generator ────────────────────────────────────────────────────────────

def _build_connection_log_section(repo_root: str = ".") -> str:
    """Embed today's IBM Quantum connection log into the C.I.O article."""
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


def generate_cio_article(
    post_date: datetime.date | None = None,
    cycle_index: int = 0,
    post_number: int = 1,
    current_rev: str = "r57",
    repo_root: str = ".",
) -> CIOGeneratedArticle:
    """Generate one C.I.O evening article draft."""
    if post_date is None:
        post_date = datetime.date.today()

    date_str = post_date.strftime("%Y-%m-%d")
    day = post_date.day

    slot = _determine_slot(day, cycle_index)
    scenario = _GAME_SCENARIOS[slot]
    fiku = _FIKU_BY_SLOT[slot]

    article_id = hashlib.sha1(f"cio-{date_str}-{slot}-{post_number}".encode()).hexdigest()[:10]
    checksum = hashlib.sha1(f"{article_id}-cio-{current_rev}-{AMAGI_ALTITUDE_M}".encode()).hexdigest()[:8]

    meta = CIOArticleMetadata(
        article_id=article_id,
        date=date_str,
        slot=slot,
        fiku_shape=fiku["shape"],
        security_level=scenario["security_unlock"],
        morning_bridge_key=scenario["morning_bridge_key"],
        cure_ref=current_rev,
        post_number=post_number,
        checksum=checksum,
    )

    markdown = (
        _build_header(meta)
        + _build_intro(meta, scenario)
        + _build_game_analysis(meta, scenario)
        + _build_morning_bridge(meta, scenario)
        + _build_mente_meter(meta)
        + _build_security_tech(meta)
        + _build_variety_stage()
        + _build_amagi_field_event()
        + _build_connection_log_section(repo_root=repo_root)
        + _build_footer(meta)
    )

    filename = f"{date_str}_cio_series_{current_rev}_evening{post_number:02d}.md"

    return CIOGeneratedArticle(metadata=meta, markdown=markdown, filename=filename)


def generate_cio_and_save(
    output_dir: str = "docs/note_drafts",
    post_date: datetime.date | None = None,
    cycle_index: int = 0,
    post_number: int = 1,
    current_rev: str = "r57",
    repo_root: str = ".",
) -> str:
    """Generate C.I.O article and save to output_dir. Returns the saved file path."""
    import os
    article = generate_cio_article(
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
