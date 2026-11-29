# ChartUI / Cure-Oracle QPU Backend — CLAUDE.md

## Versioning
- Pattern: `cure-{era}-r{rev}` — era driven by MENTE score, rev increments per phase
- Current rev: **r15** (Phase W — PPC game state machine + Gemini-Candy-Flash vs Sonnet-Score-API virtual benchmark)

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
