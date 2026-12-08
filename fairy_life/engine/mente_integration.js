/**
 * フェアリーライフ → MENTE係数個別化エンジン
 * Gemini-Candy-Flash-API Key認証 / 合成APIデータ対応
 *
 * 固定値 MENTE_CONST = φ×√2 ≈ 2.2882 を
 * フェアリーライフのプレイ結果によって個別化する
 */

const MENTE_BASE = 1.6180339887 * Math.SQRT2; // 2.28824816...

// CA ルール係数 (Wolfram クラスに基づく)
const CA_RULE_MODIFIERS = {
  'Life_B3S23':     1.00, // 基準 (Conway's Game of Life)
  'Rule_30':        0.95, // クラス3 カオス → 閾値緩和
  'Rule_90':        1.02, // クラス2 フラクタル
  'Rule_110':       1.08, // クラス4 チューリング完全 → 最難関
  'Rule_184':       0.98, // 交通流モデル
  'HighLife_B36S23':1.05, // レプリケーター
  'DayNight_B3678': 1.03, // 対称ルール
  'Lenia':          1.12, // 連続値 → 最高精度
  'FlowLenia':      1.15, // 多種共存生態系 → 最高難度
};

// 5文明係数
const CIVILIZATION_MODIFIERS = {
  red:    1.03, // 火(グー/突破) — 攻撃的、高リスク
  blue:   0.98, // 水(パー/包容) — コントロール、低閾値
  green:  1.00, // 自然(チョキ/育成) — バランス型
  yellow: 0.96, // 光(防御/ジョーカー) — 守り、最も緩い閾値
  purple: 1.06, // 闇(逆転/ジョーカー) — 最高リスク
};

// 発酵段階係数 (蛇腹カードの熟成度)
const FERMENTATION_MODIFIERS = {
  1: 0.95, // 種まき (チップ配置開始)
  2: 1.00, // 折り込み発酵 (立体化)
  3: 1.08, // 完熟 (16マス完成)
};

// パターン達成ボーナス
const PATTERN_BONUSES = {
  still_life:   0.00,  // 固定物体 (ブロックなど)
  oscillator:   0.02,  // 振動子 (ブリンカーなど)
  glider:       0.05,  // グライダー (移動体)
  glider_gun:   0.10,  // グライダー銃 (無限増殖)
  replicator:   0.15,  // レプリケーター (ハイライフ)
  highway:      0.08,  // ハイウェイ (ラングトンのアリ)
  turing_full:  0.20,  // チューリング完全構造 (ルール110)
};

// Gemini API認証トークンによる補正
const API_AUTH_BONUS = {
  'gemini_candy_flash': 0.03,  // Gemini-Candy-Flash-API認証時ボーナス
  'synthetic_data':     -0.02, // 合成データ使用時 (わずかに厳しく)
  'live_data':           0.00, // ライブデータ (基準)
};

/**
 * フェアリーセッションからMENTE係数を計算
 * @param {Object} fairySession - フェアリーライフのプレイセッション
 * @returns {number} 個別化されたMENTE係数
 */
function getFairyMenteConst(fairySession = {}) {
  const {
    ca_rule = 'Life_B3S23',
    civilization = 'green',
    fermentation_stage = 1,
    pattern_achieved = 'still_life',
    api_auth_type = 'live_data',
    // 髪型カード × シャンプーブースト
    haircard_civilization = null,
    shampoo_applied = false,
  } = fairySession;

  let modifier = 1.0;

  // CAルール係数
  modifier *= (CA_RULE_MODIFIERS[ca_rule] || 1.0);

  // 文明係数
  modifier *= (CIVILIZATION_MODIFIERS[civilization] || 1.0);

  // 発酵段階係数
  modifier *= (FERMENTATION_MODIFIERS[fermentation_stage] || 1.0);

  // パターンボーナス
  modifier += (PATTERN_BONUSES[pattern_achieved] || 0.0);

  // API認証ボーナス
  modifier += (API_AUTH_BONUS[api_auth_type] || 0.0);

  // 髪型カード一致ボーナス (フェアリー文明 = 髪型文明)
  if (haircard_civilization && haircard_civilization === civilization) {
    modifier += 0.04; // シナジーボーナス
  }

  // シャンプー/リンスケアボーナス (美容器具連動)
  if (shampoo_applied) {
    modifier += 0.015; // ケアボーナス
  }

  const result = MENTE_BASE * modifier;

  return {
    mente_const: +result.toFixed(6),
    base: MENTE_BASE,
    modifier: +modifier.toFixed(4),
    breakdown: {
      ca_rule_mod: CA_RULE_MODIFIERS[ca_rule] || 1.0,
      civ_mod: CIVILIZATION_MODIFIERS[civilization] || 1.0,
      stage_mod: FERMENTATION_MODIFIERS[fermentation_stage] || 1.0,
      pattern_bonus: PATTERN_BONUSES[pattern_achieved] || 0.0,
      api_bonus: API_AUTH_BONUS[api_auth_type] || 0.0,
    },
    exceeded_base: result > MENTE_BASE,
  };
}

/**
 * Gemini-Candy-Flash-API セッション初期化
 * @param {string} apiKey - Gemini API キー
 * @param {Object} playerProfile - プレイヤープロファイル
 */
async function initGeminiFairySession(apiKey, playerProfile = {}) {
  // API認証確認
  const authType = apiKey.startsWith('GCF-') ? 'gemini_candy_flash' : 'live_data';

  // プレイヤーの文明診断 (5文明から選択)
  const diagnosis = diagnoseCivilization(playerProfile);

  // フェアリーライフゲーム開始
  const session = {
    api_auth_type: authType,
    civilization: diagnosis.civilization,
    ca_rule: diagnosis.preferred_ca_rule,
    fermentation_stage: 1,
    pattern_achieved: 'still_life',
    haircard_civilization: diagnosis.civilization,
    shampoo_applied: playerProfile.beauty_product_linked || false,
    started_at: Date.now(),
  };

  const menteResult = getFairyMenteConst(session);

  return {
    session,
    mente_const: menteResult.mente_const,
    modifier: menteResult.modifier,
    message: `MENTE個別化完了: ${menteResult.mente_const.toFixed(4)} (基準${MENTE_BASE.toFixed(4)}の${((menteResult.modifier - 1) * 100).toFixed(1)}%調整)`,
  };
}

/**
 * 5文明診断 (プレイヤープロファイルから)
 */
function diagnoseCivilization(profile = {}) {
  const { play_style, preferred_color, risk_tolerance } = profile;

  if (risk_tolerance === 'high' && play_style === 'aggressive') {
    return { civilization: 'purple', preferred_ca_rule: 'Rule_110' };
  } else if (play_style === 'control') {
    return { civilization: 'blue', preferred_ca_rule: 'Rule_90' };
  } else if (play_style === 'growth') {
    return { civilization: 'green', preferred_ca_rule: 'Life_B3S23' };
  } else if (play_style === 'defense') {
    return { civilization: 'yellow', preferred_ca_rule: 'Rule_184' };
  } else {
    return { civilization: 'red', preferred_ca_rule: 'HighLife_B36S23' };
  }
}

// 使用例
/*
const result = getFairyMenteConst({
  ca_rule: 'Rule_110',         // チューリング完全
  civilization: 'purple',      // 闇文明
  fermentation_stage: 3,       // 完熟
  pattern_achieved: 'glider_gun', // グライダー銃
  api_auth_type: 'gemini_candy_flash',
  haircard_civilization: 'purple',
  shampoo_applied: true,
});
// → mente_const ≈ 2.68 (基準2.29より+17%)
*/

export { getFairyMenteConst, initGeminiFairySession, diagnoseCivilization, MENTE_BASE };
