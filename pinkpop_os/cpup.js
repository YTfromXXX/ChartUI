/**
 * CPUP — Cross-Parallel-Universe Processor
 * Routes queries to Claude Haiku/Sonnet/Opus based on MENTE score
 * PinkPop-OS HexaBubble v0.1-CandyPop
 */

const PHI   = 1.6180339887;
const SQRT2 = Math.SQRT2;
const MENTE_BASE = PHI * SQRT2; // ≈ 2.2882

const CIV_MOD = { red: 1.03, blue: 0.98, green: 1.00, gold: 0.96, purple: 1.06 };

const TIER = [
  { name: 'sprout',  model: 'claude-haiku-5-5',   max: 2.0,       emoji: '🌱' },
  { name: 'blossom', model: 'claude-sonnet-5-5',   max: 2.5,       emoji: '🌸' },
  { name: 'bloom',   model: 'claude-opus-5-5',     max: Infinity,  emoji: '🌺' },
];

function calcMente(gta = {}, genshin = {}) {
  // GTA modifier
  let gtaMod = 1.0;
  if ((gta.money || 0) >= 10_000_000) gtaMod += 0.06;
  else if ((gta.money || 0) >= 1_000_000) gtaMod += 0.03;
  if (gta.wanted === 0) gtaMod += 0.01;
  else if ((gta.wanted || 0) >= 4) gtaMod -= 0.04;
  gtaMod *= CIV_MOD[gta.civ] || 1.0;
  gtaMod = Math.max(0.5, gtaMod);

  // Genshin modifier
  const resin = genshin.resin || 0;
  let gsMod = 1.0;
  if (resin >= 155) gsMod = 0.92;
  else if (resin >= 100) gsMod = 0.96;
  else if (resin < 40) gsMod = 1.08;
  gsMod = Math.max(0.8, Math.min(1.2, gsMod));

  return MENTE_BASE * gtaMod * gsMod;
}

function getTier(mente) {
  return TIER.find(t => mente < t.max) || TIER[TIER.length - 1];
}

/**
 * Route a prompt to the appropriate Claude model tier
 * @param {string} prompt
 * @param {object} gameState - { gta, genshin }
 * @returns {{ model: string, tier: string, mente: number }}
 */
function route(prompt, gameState = {}) {
  const mente = calcMente(gameState.gta, gameState.genshin);
  const tier  = getTier(mente);
  return {
    model: tier.model,
    tier:  tier.name,
    emoji: tier.emoji,
    mente: Math.round(mente * 10000) / 10000,
  };
}

module.exports = { calcMente, getTier, route, MENTE_BASE, TIER };
