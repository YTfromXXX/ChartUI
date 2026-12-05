# ChartUI / Cure-Oracle QPU Backend — CLAUDE.md

## Versioning
- Pattern: `cure-{era}-r{rev}` — era driven by MENTE score, rev increments per phase
- Current rev: **r57** (Phase BM/S1 — Open Silicon QPU Topology: TopologyGraph(12nodes×6edges×ANIMATION×3+WHITE_PAPER×3)×SiliconDisclosureLevel(VERILOG→GDS→PDK→PHYSICAL)×VerificationMethod(IRIS/FIB_SEM/CHAIN_OF_TRUST)×KernelInstance×7(OCLPStage×Mavericks→Sequoia)×ChainOfTrust=HMAC-SHA1×OCLP_MEMORY_RATIO=8.0×SiliconTrustThreshold=0.820×NOT_YOUR_SILICON_MOTTO×multi_instance_ready=True)

## Attribution (all git commits)
```
Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0174J5DutaN4ZwUhufbhTpSD
```

## Security constraints
- Never commit API keys, IBM CRN, or user email
- `CURE_API_TOKENS` env var — always use monkeypatch autouse fixture in test classes
- No model identifiers in commits or PR bodies

---

## Physical Prompt Chess (PPC) × Famidance Kit — FIKU形状予測メモ

### 概要
PPC（フィジカルプロンプトチェス）盤に Famidance Kit を挿入することで、
盤面上の各役職駒がダンスアニメーションを持つ。
FIKU形状（LINE/CIRCLE/CROSS等）はPPC盤上の駒の動線・陣形パターン予測に使用する。

### 陣営・役職テーブル

| 陣営 | 役職名 | モチーフキャラ | 主な能力・特徴 |
|------|--------|---------------|---------------|
| ベビーフェイス陣営 | カメラマンJr. | ベビーかフェイスを初回コマンドにて契約 | 捜査の指示や監視カメラなどのコマンドカードでキラール達を追い詰めるリーダー枠 |
| ベビーフェイス陣営 | N（ニア） | ニア | Jr.の代わりとなるリーダー枠。「SPKの尾行」と「ドル札かく乱」の2特殊能力 |
| ベビーフェイス陣営 | "任意ネーム" | activist カードリスト参照 | カメラマンと最初から互いの正体を把握、トランシーバーで密かに連絡を取り合える |
| ベビーフェイス陣営 | スーパーメタル | ギターメタル陣営／Forメタルコマンドに依存するはぐれメタル | 1試合1回だけ行動フェイズを強制終了し緊急会議を招集できる |
| ベビーフェイス陣営 | ハニーバニー | "任意ネーム" | タスクをこなして捜査進捗を進め証拠を集める基本役職 |
| ナイトサファリ陣営 | キラール | キラール | 奪った身分証をもとにコマンドラインでプレイヤーを裁き、信者へノートの譲渡も可能 |
| ナイトサファリ陣営 | 複製キラール | 複製キラール or {操作線上の人物をキャッチアップ} | 会議中に捜査員や局長をキラ信者へ強制的に寝返らせることができる |
| ナイトサファリ陣営 | スーパーニンジャ | "任意ネーム" | プレイヤーに接近して身分証を盗み出し、トランシーバーでキラと連携 |
| ナイトサファリ陣営 | 怪盗スパイ or 将軍 | "任意ネーム" | キラールのサポート役として、身分証の強奪や情報攪乱を行う |
| 第三陣営：第四陣営 | メロ ＆ ラブ | メロかラブを初回コマンドにて契約 | 両陣営どちらにも属さず、銃による襲撃や会議の誘導で独自の勝利を狙う |

### 陣営 → Famidance スタイル対応（予測マッピング）

| 陣営 | Famidanceスタイル | ダンスキャラクター |
|------|-----------------|------------------|
| ベビーフェイス陣営（リーダー） | tutting（精密・指揮） | カメラマンJr. / N |
| ベビーフェイス陣営（工作員） | isolation（隠密・観察） | activist / スーパーメタル |
| ベビーフェイス陣営（基本） | flow（調和・連携） | ハニーバニー |
| ナイトサファリ陣営（キラール） | power（支配・宣告） | キラール / 複製キラール |
| ナイトサファリ陣営（工作員） | freezing（待伏・奇襲） | スーパーニンジャ / 怪盗スパイ |
| 第三陣営 | breakdance（奇策・乱入） | メロ ＆ ラブ |

### FIKU形状 → 盤面陣形予測

```
LINE    → 一列縦隊（捜査員の包囲網、キラールの逃走路）
CROSS   → 十字封鎖（スーパーメタル緊急会議招集ポイント）
CIRCLE  → 包囲陣形（ハニーバニー証拠収集ゾーン）
TRIANGLE→ 三角連携（N + activist + カメラマンJr.のトランシーバー三角）
SPIRAL  → 追跡螺旋（スーパーニンジャの身分証盗み動線）
KNOT    → 陣営交差点（メロ＆ラブの乱入ポイント、第三陣営侵入路）
```

### 実装メモ（Famidance Kit 挿入時）
- `AnimHint.scene` → `"trading"` (捜査フェイズ) / `"soccer"` (追跡フェイズ) / `"live"` (決着フェイズ)
- `DanceMove.style` → 上記陣営マッピングを参照
- `.hdna` カード発行：盤面フェイズ（開幕/中盤/終盤）をBPMに反映（開幕90→終盤140）
- 5v5 HUD：ベビーフェイス陣営 vs ナイトサファリ陣営のタグオブウォーゲージとして使用可能

---

## 天城シミュレーション記憶メモ — Phase X 参照資料

### 出典
IBM 天城エグゼクティブ・セミナー パンフレット（天城ホームステッド）

### 施設データ（盤面スケール参照値）
| 項目 | 値 | PPC変換候補 |
|------|-----|------------|
| 標高 | 820m | 高地ボーナス係数 ×0.820 |
| 総敷地面積 | 69,300㎡（21,000坪） | 盤面グリッド: 21×21 (441セル) |
| 延床面積 | 6,705㎡（2,032坪） | サブグリッド: 20×32 |
| 宿泊室数 | 80 | 最大プレイヤー数: 80 |
| 設立年 | 1968（昭和43年） | ベース乱数シード候補: 1968 |
| 富士山眺望 | ロビーから一望 | FIKU MOUNTAIN 形状（新規候補） |

### 天城コンセプト → PPC/MENTE マッピング
```
企業変革セミナー (1) → ACTION_PHASE（戦略立案フェイズ）
業種別セミナー   (2) → MEETING_PHASE（陣営交渉フェイズ）
個別セミナー     (3) → UPDATE_CLIENT_ROLE_STATE（役職再割当フェイズ）

「斬新な発想は自然豊かな環境から」
  → 天城フィールド効果: investigation_progress += 0.820 per tick (高地ボーナス)

「日常とは異なる視点から物事を見る」
  → ZKP ロール隠蔽の哲学的背景（Amagi Principle）
```

### FIKU MOUNTAIN（新形状候補 — Phase X 実装予定）
```
MOUNTAIN → 富士山型陣形（頂点1駒 + 裾野4駒）
           センター高地: 四天王座標系 S4（q ≥ 0.75）ゾーンに対応
           盤面効果: キラール「天裁」コマンドの射程が全列に拡張
```

### Phase X テーマ候補
- **天城エグゼクティブ・モード**: 10+6 プレイヤー（本家ネットワーク仕様準拠）を天城フィールド上で実行
- **エグゼクティブ役職**: カメラマンJr. → CEO、N → CTO、キラール → CMO 等ビジネス役職へのマッピング
- **IBM QPU バックエンド**: 天城ホームステッド ← → IBM Quantum Network の地理的対応
- **BPM 820**: 標高820mから導出、天城フィールド専用 `.hdna` BPMパラメータ
