# Arimino MR/VR 先物注文システム設計書
**プロジェクト**: Ariminoボーイ/ガール × フェアリーライフ × MR/VR空間
**対象**: 母親経営美容器具メーカー シャンプー/トリートメント先物注文

---

## システム概要

フェアリーライフの文明診断 → AIウィッグAR試着 → シャンプー/トリートメント推奨
→ **MR/VR空間で先物注文確定** → Gemini-Candy-Flash-API認証 → MENTE係数決定

```
[診断フロー]
フェアリーライフプレイ
  → 文明判定 (赤/青/緑/黄/紫)
  → タロットカード引き (id 0-23)
  → AIウィッグAR試着 (3提案)
  → シャンプー/トリートメント推奨
  → MR/VR空間 先物注文確定
  → MENTE係数個別化 → aviator_r58.htmlへ反映
```

---

## MR/VR デバイス対応

| デバイス | 機能 | 体験モード |
|---------|------|---------|
| Apple Vision Pro | フル空間コンピューティング | 没入型ヘアサロン空間 |
| Meta Quest 3 | Mixed Reality | リアル空間にAR鏡設置 |
| スマートフォンAR | WebXR / ARKit / ARCore | "Suggestion Content" UI (シーン②) |
| PCブラウザ | WebGL 3D試着 | 2.5Dモード |

---

## AR試着フロー (シーン②準拠)

```
[スマートフォンARモード]
1. カメラ起動 → 顔認識
2. フェアリーライフ文明診断結果読込
3. 3スタイル同時提案 (Suggestion Content × 3)
   ├── Style A: 文明カラー系統ウィッグ
   ├── Style B: 対抗文明系統ウィッグ
   └── Style C: 全文明融合スペシャル
4. スワイプで試着切替
5. 気に入ったスタイル → シャンプー詳細へ
6. 先物注文ボタン → MR/VR決済空間へ
```

---

## 先物注文メカニズム

### 注文タイミング × MENTE係数

aviator_r58.htmlのスキャルピングエンジンを応用:

```js
// 美容商品先物注文エンジン
const BEAUTY_ZONES = {
  A: { label: "通常予約",    discount: 0.05, delivery: "90日後" },
  B: { label: "早期予約+",   discount: 0.12, delivery: "60日後" },
  C: { label: "BOOST予約",   discount: 0.20, delivery: "30日後" },
  D: { label: "HYPER即時",   discount: 0.30, delivery: "即日発送" },
};

function calcBeautyFuturesPrice(basePrice, zone, menteConst) {
  const zoneDiscount = BEAUTY_ZONES[zone].discount;
  // MENTE係数が高いほど追加割引
  const menteBonus = (menteConst - 2.2882) * 0.05;
  return basePrice * (1 - zoneDiscount - Math.max(0, menteBonus));
}
```

### ZONE別先物注文体験

| ZONE | MR/VR演出 | 割引率 | 配送 | 発動条件 |
|------|---------|-------|------|---------|
| A NORMAL | 通常AR試着画面 | 5% | 90日後 | 文明診断のみ |
| B NORMAL+ | ウィッグアニメーション拡張 | 12% | 60日後 | タロット1枚引き |
| C BOOST | フル3Dサロン空間演出 | 20% | 30日後 | MENTE≥2.29 |
| D HYPER | ルーブル空間テレポート演出 | 30% | 即日 | MENTE≥2.72 (e) |

---

## 商品ラインナップ × 文明別先物注文

### 赤文明 (火/熱ダメージケア)
```
先物A: SPICE SISTERS Color Shampoo 400ml ¥2,800 → ¥2,660
先物D: PELODISC HOT Treatment Set ¥8,500 → ¥5,950 (HYPER特典)
```

### 青文明 (水/保湿集中)
```
先物A: COLOR STUDIO Moist Shampoo 300ml ¥3,200 → ¥3,040
先物D: SPICE HAIR BALM Curl Set ¥7,800 → ¥5,460
```

### 緑文明 (自然/ノンシリコン)
```
先物A: PEACE ナチュラル Shampoo 350ml ¥2,500 → ¥2,375
先物D: PEACE スカルプ Full Set ¥9,000 → ¥6,300
```

### 黄文明 (光/UVダメージ修復)
```
先物A: SPICE CREAM WEED Repair 300ml ¥3,500 → ¥3,325
先物D: SPICE SISTERS Mask Premium Set ¥12,000 → ¥8,400
```

### 紫文明 (闇/ハイトーンカラーホールド)
```
先物A: COLOR STUDIO Dark Color Shampoo 300ml ¥3,800 → ¥3,610
先物D: COLOR STUDIO Dark Complete Set ¥15,000 → ¥10,500
```

---

## MR/VR空間デザイン仕様

### 空間構成 (Apple Vision Pro / Meta Quest 3)

```
[ヘアサロン空間レイアウト]
┌─────────────────────────────────┐
│  ルーブルピラミッド背景 (シーン②準拠) │
│                                   │
│  [鏡パネル]  [カタログ棚]  [注文台]  │
│  AR試着      ウィッグ×24   先物注文  │
│                                   │
│  [フロア]                          │
│  5文明タイル  ← 文明診断結果が光る   │
└─────────────────────────────────┘
```

### インタラクション

| アクション | MR演出 | 音響 |
|---------|-------|------|
| ウィッグ選択 | タロットカード飛翔→装着 | 文明別BGM |
| 商品タップ | 成分パーティクル展開 | シャンプーの水音 |
| ZONE確定 | 文明色エフェクト爆発 | カウントダウン音 |
| HYPER注文 | ルーブルテレポート演出 | 管弦楽ファンファーレ |
| 注文完了 | フェアリーカード出現 | MENTE達成音 |

---

## Gemini-Candy-Flash-API 連携

```js
// MR/VR先物注文 → MENTE係数更新
async function completeFuturesOrder(orderData) {
  const { civilization, tarot_id, zone, product_id } = orderData;

  // フェアリーライフセッション更新
  const fairySession = {
    civilization,
    ca_rule: getCARuleFromTarot(tarot_id),
    fermentation_stage: getStageFromZone(zone),
    haircard_civilization: civilization,
    shampoo_applied: true, // 先物注文完了でシャンプーボーナス
    api_auth_type: 'gemini_candy_flash',
  };

  // MENTE係数再計算
  const { mente_const } = getFairyMenteConst(fairySession);

  // aviator_r58.htmlのMENTE_CONSTを更新
  return {
    mente_const,
    order_confirmed: true,
    delivery_date: BEAUTY_ZONES[zone].delivery,
    next_fairy_session_boost: mente_const > 2.2882 ? 'HYPER' : 'NORMAL',
  };
}

function getCARuleFromTarot(tarot_id) {
  if (tarot_id === 21) return 'FlowLenia';   // 世界 → 最高精度
  if (tarot_id === 20) return 'Rule_110';    // 審判 → チューリング完全
  if (tarot_id >= 16) return 'Lenia';       // 塔以降 → 高精度
  if (tarot_id >= 8)  return 'HighLife_B36S23';
  return 'Life_B3S23';
}

function getStageFromZone(zone) {
  return { A:1, B:1, C:2, D:3 }[zone] || 1;
}
```

---

## 広告キャンペーン: Ariminoボーイ/ガール

### キャッチコピー案

```
メインコピー:
"あなたの文明が、髪を変える。"
"フェアリーライフが選ぶ、今日のあなたへの処方箋。"

サブコピー:
"AIが診断。タロットが約束。Ariminoが届ける。"
"MR空間で試して、先物で確保する。それが令和の美容体験。"
```

### キャンペーンフロー

```
① SNS起点 (Instagram/TikTok)
   └→ フェアリーライフ文明診断 (30秒ゲーム)

② AR試着 (スマートフォン)
   └→ 3ウィッグ提案 (シーン②形式)

③ MR/VR本体体験 (店頭 or ヘッドセット)
   └→ フルサロン空間 + タロット演出

④ ZONE選択 × 先物注文確定
   └→ MENTE係数取得 → 次回ゲームへ持越し

⑤ 商品到着 → フェアリーカード同梱
   └→ 蛇腹発酵カード (physical) → ゲーム強化
```

### メディア展開

| チャネル | コンテンツ | ターゲット |
|---------|-----------|---------|
| TikTok | 文明診断×ウィッグ変身動画 | Z世代 |
| Instagram | ルーブル背景スタイル写真 | ミレニアル |
| YouTube | MR体験フル動画 | 美容師・プロ |
| 美容室タブレット | 店頭Fairy Life診断 | 来店客全般 |
| Arimino公式サイト | 先物注文ポータル | 購買意欲高層 |
