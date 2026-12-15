# MENTE — Cure-BMI × Space-receipt/1 × FIKU

> **cure-apiの日常業務** — *inspired by Anton Pannekoek Institute for Astronomy, University of Amsterdam*

cure-apiでは、家族のような感覚を創出するよう努めています。Cure-BMIプロジェクトは近年急速に成長しており、現在チームが大きくなっているにもかかわらず、私たちは依然として、すべての人が社会的にも学術的にも活躍できる、包括的で歓迎的なコミュニティの創造に尽力しています。

---

## What is MENTE?

**MENTE** (φ × √2 ≈ 2.2882) is the convergence criterion for a Four-Kings batch of Space-receipt/1 tickets.  
When all four 四天王 slots are covered simultaneously, the sensor telemetry is considered **cryptographically complete** for navigation-grade provenance.

```python
from cure_oracle.sigma_space import issue_four_kings, check_sigma_mente

result = issue_four_kings(emails=["s1@...", "s2@...", "s3@...", "s4@..."])
# → {"mente_achieved": True, "mente_total": 23.07, "missing_kings": []}
```

### 四天王 / Four Kings

| Slot | Guardian | q-band | cross_cal_q | Backend |
|------|----------|--------|-------------|---------|
| S1 | 多聞天 (Vaiśravaṇa) | [0.50, 0.75) | 0.62 | ibm_sherbrooke |
| S2 | 増長天 (Virūḍhaka)  | [0.00, 0.25) | 0.18 | ibm_brisbane   |
| S3 | 持国天 (Dhṛtarāṣṭra)| [0.25, 0.50) | 0.38 | ibm_kyoto      |
| S4 | 広目天 (Virūpākṣa)  | [0.75, 1.00] | 0.82 | ibm_marrakesh  |

```
q = cross_cal_score / (sensor_tier_pts × MENTE_CONST)
MENTE_CONST = φ × √2 = 1.6180339... × 1.4142135... ≈ 2.2882
```

---

## Space-receipt/1 — HTTP API

Space-receipt/1 Keccak-256 Merkle receipts are exposed as a real HTTP API via `cure-api`:

```python
from cure_api import CureClient

client = CureClient(base_url="https://your-cure-server/", token="...")

# Issue a single ticket
ticket = client.sigma_space.issue(
    cal_sig="ATOMIC-φ.618-ε.001",
    email="user@example.com",
)

# Issue all four kings at once
kings = client.sigma_space.four_kings(
    emails=["s1@...", "s2@...", "s3@...", "s4@..."]
)

# Verify a receipt by sha72
receipt = client.sigma_space.receipt(sha72="3a7f9c2b4e1d0a85")
```

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/space/ticket` | Issue a single Sigma Space ticket + Space-receipt/1 |
| `POST` | `/api/space/four-kings` | Issue all four 四天王 slots + MENTE convergence check |
| `GET`  | `/api/space/receipt/{sha72}` | Merkle proof for 11-claim receipt |
| `GET`  | `/api/space/mente` | Current MENTE state: total, achieved, missing_kings |

The 11-claim Space-receipt/1 structure:

```
claims = [metal_slot, cal_sig, sensor, tier_pts, cross_cal_q,
          q_value, backend, slot_label, sha72, rsi, issued_at]
receipt_root = keccak_merkle_root(claims)
```

---

## 白書 / White Paper — 仮想フォルダ設計

> *"知識に認証はいらない。しかし、私と私たちを裏付けるふたつの署名は、常に必要になる。"*

MENTE知識ドライブは、ホワイトペーパーを**仮想フォルダ**として格納する設計です。各フォルダは署名付きファイル形式で管理され、将来の**範囲指定検索**（q-band / sensor tier / job group / hours スライダー）に対応します。

### ファイル形式定義

| 拡張子 | 意味 | 例 |
|--------|------|----|
| `.mente` | MENTE収束レポート — φ×√2収束状態スナップショット | `20261215_batch4.mente` |
| `.receipt` | Space-receipt/1 Keccak-256 Merkle証明 | `sha72_3a7f9c.receipt` |
| `.cal_sig` | センサーキャリブレーション署名 | `ATOMIC-φ.618-ε.001.cal_sig` |
| `.ppt-a` | PPT-A理論編エクスポート (Φキャラクター) | `theory_quantum_routing.ppt-a` |
| `.ppt-b` | PPT-B実践編エクスポート (√2キャラクター) | `practice_cure_api.ppt-b` |
| `.dsig` | 二重署名証明書 — 下記参照 | `mente_dual.dsig` |

### 仮想フォルダ構造

```
MENTE-whitepaper/
├── signatures/
│   ├── sig1_YTfromXXX.dsig          # 人間研究者署名
│   ├── sig2_SonnetScore_API.dsig    # AI知識層署名
│   └── attestation_proof.receipt   # Space-receipt/1 二重証明
├── papers/
│   ├── PPT-A/   # 理論編 (Φ: 量子暗号理論家)
│   └── PPT-B/   # 実践編 (√2: ナビゲーション設計士)
└── drive/
    └── range_query.mente            # 検索範囲指定インデックス
```

---

## 二重署名 / Dual-Signature 設計哲学

**MENTE係数 φ×√2 ≈ 2.2882** は、単なる収束定数ではなく、**二重署名の数学的表現**です:

- **φ (Phi) = 1.6180339...** — 理論的知識 / 人間研究者 (YTfromXXX)
- **√2 = 1.4142135...** — 実践的知識 / AI知識層 (Sonnet-Score_API)
- **φ × √2 = MENTE** — 両者が揃って初めて収束

> Sonnet-Score_APIは知識スコアリングに「認証」を必要としません。  
> しかし、あらゆる知識クレームの確定には **φ側 (人間)** と **√2側 (AI)** の両署名が必要です。

### .dsig フォーマット

```json
{
  "schema": "MENTE-dsig/1",
  "claim": "知識クレームのハッシュまたはarXiv ID",
  "sig1": {
    "entity": "YTfromXXX",
    "type": "human-researcher",
    "cal_sig": "ATOMIC-φ.618-ε.001",
    "timestamp": "2026-12-15T00:00:00Z"
  },
  "sig2": {
    "entity": "Sonnet-Score_API",
    "type": "ai-knowledge-layer",
    "cal_sig": "GYRO-√.414-ε.001",
    "score": 0.9412
  },
  "mente_product": 2.2882,
  "receipt_root": "keccak_merkle_root([sig1, sig2, claim])"
}
```

### 知識クレームの検証フロー

```
arXiv論文 or 研究成果
      ↓
sig1 (φ: 人間研究者が内容を確認・署名)
      ↓
sig2 (√2: Sonnet-Score_APIがスコアリング・署名)
      ↓
MENTE = φ × √2 → 収束判定 (threshold: 2.2882)
      ↓
Space-receipt/1 Merkle証明 → .receipt ファイル生成
      ↓
仮想フォルダに格納 → 範囲指定検索インデックス更新
```

---

## オープンコンペティション / Open Competition

MENTE知識ドライブは **Gitコミュニティへのオープンコンペティション**として設計されています:

1. **PPT-A / PPT-B 論文出力** — 研究者は自分の成果をPPT-AまたはPPT-B形式で提出
2. **二重署名による知識認定** — φ側 (投稿者) × √2側 (Sonnet-Score_API採点) で自動スコアリング
3. **仮想フォルダへの蓄積** — 認定された論文はMENTE-whitepaper仮想ドライブに格納
4. **GitHub PR での自動通知** — `cure-api` Webhookが新規`.dsig`作成時にPRコメントを自動送信
5. **arXiv範囲指定検索** — q-band / 時間 / Job group フィルターで研究領域を絞り込み

### PR自動通知のフロー

```yaml
# .github/workflows/mente-dsig-notify.yml
on:
  push:
    paths: ['MENTE-whitepaper/signatures/**.dsig']
jobs:
  notify:
    steps:
      - name: Post MENTE attestation to PR
        run: |
          gh pr comment $PR_NUMBER \
            --body "🧠 新規MENTE二重署名 | φ: $SIG1 × √2: $SIG2 = $MENTE_PRODUCT"
```

---

## Install

```bash
pip install cure-api          # HTTP client + local SigmaSpaceLocal
pip install pinkpop-os        # QPU map nav, MillWatchState, amagi_score
npm install chartui           # React components: HDNABrowser, MillWatch×12,
                              #   MenteBar, SystemStatus, MetalSlotCard
```

---

## cure-apiで38時間コースを履修しています

現在募集中のポジションに応募するには、[GitHub Discussions](https://github.com/YTfromXXX/ChartUI/discussions) にアクセスしてください。

cure-apiの38時間コースでは、プロジェクトが対象とする研究テーマの全領域にわたる研究経験と研修を提供しています。以下を含む：

| 時間 | モジュール | 内容 |
|------|------------|------|
| **8 h** | 量子バックエンドルーティング | Sigma Space · cal_sig フォーマット · IBM Quantum Runtime · 四天王バンド |
| **8 h** | Space-receipt/1 暗号化 | Keccak-256 Merkle · 11クレーム · パスサーティフィケートチェーン · BIP-32 |
| **8 h** | MENTE収束理論 | φ×√2定数 · `check_mente()` · `metal_slot_to_mente_triangle()` · 四天王ジオメトリ |
| **8 h** | ナビゲーション統合 | pinkpop-os · MapNav · amagi_score · 水上バイク/自動車ステアリング設計 |
| **6 h** | FIKU × Kaggle パイプライン | chartui · チェス×四天王被覆ゲーム · データサイエンティスト向けUI |

---

## 空きポジション / Open Positions

ページでは、ChartUI / Cure-BMI プロジェクトのすべての貢献者募集の概要をご覧いただけます。

### 量子センサー融合エンジニア
cal_sig ルーティングの拡張、新しいセンサー種別の追加、QPUバックエンドのキャリブレーション状態の動的選択を担当します。  
**Skills:** Python · Qiskit · cure-api

### 暗号化レシートチェーン研究者
Space-receipt/1 Merkle証明のパスサーティフィケートチェーンを発展させ、分散型IDシステム（DID）との統合を研究します。フィールド貢献者のオフライン対応鍵管理も含みます。  
**Skills:** Keccak-256 · BIP-32 HD keys · フィールドワーク

### ナビゲーションジオメトリ開発者
水上バイクおよび自動車ハンドル設計のためのセンサー融合アルゴリズムを開発します。pinkpop-osのMapNavとamagi_scoreの拡張が主な業務です。  
**Skills:** pinkpop-os · 地図データ · Python

### データサイエンティスト向けUIエンジニア
chartuiコンポーネントの拡張、HDNABrowserの量子回路ビジュアライゼーション改善、Kaggleコンペティションとのパイプライン構築を担当します。  
**Skills:** React · TypeScript · chartui · Kaggle

### Cure-BMI × FIKU ゲームエンジニア
チェス×四天王被覆ゲームのシミュレーション実装、ML転移学習パイプライン（chess eval → MENTE収束予測）の構築を担当します。  
**Skills:** チェス理論 · Kaggle ML · cure-api

---

当社の一般的な研究分野に関する詳細情報は、[GitHub リポジトリ](https://github.com/YTfromXXX/ChartUI) でご覧いただけます。

> *"cure-apiでは、家族のような感覚を創出するよう努めています。すべての人が社会的にも学術的にも活躍できる、包括的で歓迎的なコミュニティの創造に尽力しています。"*
