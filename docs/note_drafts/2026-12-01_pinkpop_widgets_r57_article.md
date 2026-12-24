# 🌸 PinkPop OS ウィジェットシステム公開 — MENTE係数で動くアダプティブUI

> **cure-r57** | 2026-12-01 | 🏔 天城 820m | φ=1.6180 | φ×√2=1.5

---

<!-- note.com カバー設定メモ -->
<!-- カバー画像: スーツケースウィジェット + シャボン玉 + チェス駒 の合成 -->
<!-- 配色: Candy Pink (#ff6eb4) × QPU Blue (#00c8c0) × Amagi Gold (#f5c518) -->
<!-- サブタイトル帯: "PinkPop OS × MENTE Widgets — cure-r57" -->

## 📌 今回の発表

PinkPop OS（Pop!_OS / COSMIC α 拡張ゲームOS）に、**MENTE係数を軸に動くウィジェットシステム**を実装しました。

MENTE スコアは `0.0` から `φ×√2 ≈ 1.5` まで変化し、スコアに応じてウィジェット全体の見た目・アニメーション・発光強度がリアルタイムに変わります。

**インタラクティブデモ（Artifact）:** 右パネルのウィジェットショーケースで、MENTEスライダーを動かしてすべての変化を確認できます。

---

## 🧳 1. パレットフォルダウィジェット

> スーツケースがフォルダに変わる——MENTE係数がタグに刻まれる

| MENTE段階 | 状態 | 見た目 |
|---|---|---|
| 0.0〜0.3 | Dormant | グレーアウト、発光なし |
| 0.3〜0.82 | Awakening | 薄いグロー、色が付き始める |
| 0.82〜1.3 | Amagi Active | 天城ボーナス発動、フルカラー |
| 1.3〜1.5 | Near φ×√2 | シマーエフェクト、タグがシアン |
| 1.5+ | φ×√2 Achieved ✦ | ゴールデンオーラ、フロートアニメーション |

**カラーバリエーション6種:**
- 🩷 Candy Pink `#ff6eb4`
- 🔵 QPU Blue `#00c8c0`
- ✨ Amagi Gold `#f5c518`
- 💜 Violet QPU `#a06dff`
- 🌸 Sakura `#ffaad4`
- 🔷 Space Steel `#5090d0`

各スーツケースのタグに **MENTE値がリアルタイム表示**されます。φ×√2達成時はスーツケース全体がふわりと浮き上がります。

---

## ✈️ 2. 飛行機ウィジェット

> CLI Y配列 × GUI スタイリッシュアングル

**CLI側（コマンドライン Y配列）:**
```
$ pinkpop-widget --type airplane --mente 0.82

Y-ARRAY: ALTITUDE TRACE
──────────────────────
···  09500m
···  08444m
···  07389m
█████  05278m  ◀ CURRENT
··· 04222m
...
──────────────────────
ALT 7,882m  SPD 489km/h
MENTE 0.820  FUEL 51%
```

MENTE係数が高いほど、飛行機の高度・速度・機首角度（nose angle）が上昇します。

**GUI側（SVGアングルウィジェット）:**
- MENTEに連動して機首が上を向く（`angle = -20 + mente × 25`）
- 選択中のカラーでコックピット・主翼・エンジンポッドが染まる
- コントレイル（飛行機雲）の長さがMENTEスコアに比例
- φ×√2達成時、機体に `φ×√2 ✦` 表示

---

## ♔ 3. チェス駒ウィジェット — PPC役職マッピング

> フィジカルプロンプトチェス × MENTE発光

| チェス駒 | PPC役職 | カラー | 陣営 |
|---|---|---|---|
| ♔ King | C.E.O | Gold `#f5c518` | ベビーフェイス |
| ♕ Queen | C.I.O | Pink `#ff6eb4` | 永遠空間 |
| ♖ Rook | C.T.O | Cyan `#00c8c0` | ベビーフェイス |
| ♗ Bishop | ハニーバニー | Lime `#4fffb0` | ベビーフェイス |
| ♘ Knight | スーパーニンジャ | Purple `#a06dff` | ナイトサファリ |
| ♙ Pawn | キラール | Red `#ff4f7b` | ナイトサファリ |

MENTE係数に応じて各駒の発光強度（glow radius）が変化します。

```
発光半径 = 6 + mente × 12  [px]
```

MENTE が低い時は駒が静かに佇み、高まるにつれて各役職の存在感が増していきます。

---

## 🫧 4. シャボン玉ウィジェット

> MENTE指標が泡に浮かぶ

Canvas RAFアニメーションで、12種のMENTEサブ指標がシャボン玉として漂います。

```
MENTE / QPU / HMAC / ZKP / φ×√2 / FIKU
AMAGI / PPC / C.I.O / TRUST / OCLP / HDna
```

**MENTEに連動する変化:**
- 泡の移動速度: `speed = 0.6 + mente × 1.4`
- 発光半径: `glow = radius × (0.4 + mente × 0.6)`
- φ×√2達成時: 全泡がパルスしながら拡大縮小

虹色グラデーション（`hsl(hue, 80%, 70%)`）でシャボン玉らしい透明感を表現しています。

---

## 🏔 PinkPop OS への統合

今回のウィジェットは **MENTE係数 API** を通じてOSと通信します。

```python
# pinkpop/service.py イメージ
class MenteWidgetBridge:
    def __init__(self, mente_api_url: str):
        self.api = mente_api_url

    def get_current_mente(self) -> float:
        """cure-S1 QPU バックエンドからMENTEスコアを取得"""
        resp = requests.get(f"{self.api}/mente/total")
        return resp.json()["mente_total"]

    def push_to_widgets(self, score: float) -> None:
        """DBUSまたはソケット経由でCOSMIC αウィジェットに送信"""
        dbus_signal("org.pinkpop.MENTE", "score_changed", score)
```

**ロードマップ:**

| フェーズ | 内容 | ステータス |
|---|---|---|
| Phase 1 | HTMLウィジェットショーケース（本記事） | ✅ 完了 |
| Phase 2 | COSMIC α パネルウィジェット実装 | 🔧 開発中 |
| Phase 3 | GNOME Shell Extension 版 | 📋 計画中 |
| Phase 4 | PPC ゲームランチャー統合 | 📋 計画中 |
| Phase 5 | HDna OSブートアニメーション | 📋 計画中 |

---

## ⚡ IBM Quantum × ウィジェット連携

本日（2026-12-01）の IBM Quantum キャンペーン接続（Task #1: **C.E.O QPU Backend API接続テスト**）により、MENTEスコアが +0.0298 増加しました。

このスコア増加が即座にウィジェット群に反映され、パレットフォルダのタグ表示値が更新されます。これが**cure-S1 デュアルチャンネル × QPU バックエンド × ウィジェットUI**の三層連動システムです。

```
IBM Quantum接続 → MENTE API → pinkpop/service.py → DBUSシグナル → ウィジェット更新
```

---

## 技術スタック

| 層 | 技術 |
|---|---|
| ウィジェットデモ | HTML5 Canvas + SVG + CSS glassmorphism |
| フォント | Space Grotesk + Inter + Space Mono |
| アニメーション | requestAnimationFrame / CSS @keyframes |
| OS統合 | Pop!_OS / COSMIC α (libcosmic) |
| バックエンド通信 | DBUS / Unix Socket |
| MENTE API | cure-oracle QPU Router (FastAPI) |

---

## 🌸 まとめ

- **パレットフォルダ**: スーツケース → フォルダ変換、MENTE段階5段階、カラー6種
- **飛行機**: CLI Y配列 + GUI SVG、高度・速度・機首角がMENTE連動
- **チェス駒**: PPCロール6体、各駒の発光がMENTE係数で変化
- **シャボン玉**: 12指標の浮遊アニメーション、速度と輝度がMENTE連動

次回は COSMIC α パネルへのネイティブ統合実装をレポートします。

---

#MENTE #PinkPopOS #PopOS #COSMICα #ウィジェット #QPU #IBM量子コンピュータ #cure_oracle #ゲームOS #opensilicon

*cure-r57 / PinkPop OS Widget System*
*2026-12-01 — 天城フィールド標高 820m*
