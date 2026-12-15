/**
 * FIKU — Genshin Impact HoYoLAB Proxy
 * Runs on localhost:7332, consumed by Lion Browser
 *
 * Setup:
 *   cp .env.example .env   # fill in GS_UID, LTUID, LTOKEN
 *   npm install
 *   npm start
 */

'use strict';
const express = require('express');
const axios   = require('axios');
const crypto  = require('crypto');
require('dotenv').config();

const app  = express();
const PORT = process.env.PORT || 7332;

// ── Auth from env ──────────────────────────────────────────────
const GS_UID    = process.env.GS_UID;
const GS_SERVER = process.env.GS_SERVER || 'os_asia';
const LTUID     = process.env.LTUID;
const LTOKEN    = process.env.LTOKEN;
const DS_SALT   = process.env.DS_SALT || '6s25p5ox5y14dn1rpo';

const BASE_URL  = 'https://bbs-api-os.hoyolab.com';
const GACHA_URL = 'https://hk4e-api-os.hoyoverse.com';

// ── CORS (all origins — localhost only service) ────────────────
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') return res.sendStatus(200);
  next();
});

// ── DS Dynamic Secret header generation ───────────────────────
// salt-based MD5 as required by HoYoLAB API
function generateDS() {
  const t = Math.floor(Date.now() / 1000).toString();
  const r = Math.random().toString(36).substring(2, 8);
  const h = crypto.createHash('md5')
    .update(`salt=${DS_SALT}&t=${t}&r=${r}`)
    .digest('hex');
  return `${t},${r},${h}`;
}

function buildHeaders() {
  return {
    'Cookie':           `ltuid_v2=${LTUID}; ltoken_v2=${LTOKEN}`,
    'DS':               generateDS(),
    'x-rpc-app_version':'2.34.1',
    'x-rpc-client_type':'5',
    'x-rpc-language':  'ja-jp',
    'User-Agent':      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Referer':         'https://www.hoyolab.com/',
    'Origin':          'https://www.hoyolab.com',
  };
}

function isConfigured() {
  return !!(GS_UID && LTUID && LTOKEN);
}

// ── GET /status ────────────────────────────────────────────────
app.get('/status', (req, res) => {
  res.json({
    ok:     true,
    uid:    GS_UID ? GS_UID.slice(0, 3) + '***' + GS_UID.slice(-2) : null,
    server: GS_SERVER,
    auth:   isConfigured(),
    lastPoll: lastPollTime ? new Date(lastPollTime).toISOString() : null,
    lastResin: lastState ? { resin: lastState.resin, resinMax: lastState.resinMax } : null,
    time:   new Date().toISOString(),
  });
});

// ── GET /resin ─────────────────────────────────────────────────
// 樹脂残量 · デイリー状況 · 探索派遣
app.get('/resin', async (req, res) => {
  if (!isConfigured()) {
    return res.status(503).json({
      error: 'Auth not configured — copy .env.example to .env and fill in GS_UID, LTUID, LTOKEN'
    });
  }
  try {
    const r = await axios.get(
      `${BASE_URL}/game_record/genshin/api/dailyNote`,
      {
        params:  { server: GS_SERVER, role_id: GS_UID },
        headers: buildHeaders(),
        timeout: 10000,
      }
    );
    if (r.data.retcode !== 0) {
      return res.status(400).json({ error: r.data.message, retcode: r.data.retcode });
    }
    const d = r.data.data;
    const resinPct = Math.round((d.current_resin / d.max_resin) * 100);
    const expeditions = (d.expeditions || []).map(e => ({
      status:    e.status,
      remainSec: parseInt(e.remained_time || '0'),
      done:      e.status === 'Finished',
    }));
    res.json({
      resin:               d.current_resin,
      resinMax:            d.max_resin,
      resinRecoverySec:    parseInt(d.resin_recovery_time || '0'),
      resinPct,
      alert:               d.current_resin >= 155,         // near cap
      dailyDone:           d.finished_task_num,
      dailyTotal:          d.total_task_num,
      extraTaskDone:       d.is_extra_task_reward_received,
      expeditions,
      expeditionsFinished: expeditions.filter(e => e.done).length,
      expeditionsTotal:    expeditions.length,
      homeCoin:            d.current_home_coin,
      homeCoinMax:         d.max_home_coin,
      parametricTransformerReady: d.transformer?.recovery_time?.reached ?? null,
    });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// ── GET /gacha ─────────────────────────────────────────────────
// ?authkey=<from game log>&gacha_type=301&page=1&end_id=0
app.get('/gacha', async (req, res) => {
  const { authkey, gacha_type = '301', page = '1', end_id = '0' } = req.query;
  if (!authkey) {
    return res.status(400).json({
      error: 'authkey required',
      hint:  'Find authkey in %USERPROFILE%\\AppData\\LocalLow\\miHoYo\\Genshin Impact\\output_log.txt'
    });
  }
  try {
    const r = await axios.get(
      `${GACHA_URL}/event/gacha_info/api/getGachaLog`,
      {
        params: { authkey, authkey_ver: '1', gacha_type, lang: 'ja', page, size: '20', end_id },
        headers: { 'User-Agent': 'Mozilla/5.0' },
        timeout: 10000,
      }
    );
    res.json(r.data);
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// ── GET /characters ────────────────────────────────────────────
app.get('/characters', async (req, res) => {
  if (!isConfigured()) return res.status(503).json({ error: 'Auth not configured' });
  try {
    const r = await axios.post(
      `${BASE_URL}/game_record/genshin/api/character`,
      { character_ids: [], role_id: GS_UID, server: GS_SERVER },
      { headers: { ...buildHeaders(), 'Content-Type': 'application/json' }, timeout: 15000 }
    );
    if (r.data.retcode !== 0) {
      return res.status(400).json({ error: r.data.message, retcode: r.data.retcode });
    }
    res.json({
      characters: r.data.data.avatars.map(c => ({
        id:      c.id,
        name:    c.name,
        element: c.element,
        level:   c.level,
        rarity:  c.rarity,
        image:   c.image,
      }))
    });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// ── GET /events (SSE) ──────────────────────────────────────────
// Lion Browser subscribes here for real-time Genshin state pushes
const sseClients = new Set();

app.get('/events', (req, res) => {
  res.writeHead(200, {
    'Content-Type':  'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection':    'keep-alive',
    'Access-Control-Allow-Origin': '*',
  });
  const hello = `data: ${JSON.stringify({ type: 'connected', time: Date.now() })}\n\n`;
  res.write(hello);

  // Send last known state immediately on connect
  if (lastState) {
    res.write(`data: ${JSON.stringify(lastState)}\n\n`);
  }

  sseClients.add(res);
  req.on('close', () => sseClients.delete(res));
});

function broadcast(data) {
  const msg = `data: ${JSON.stringify(data)}\n\n`;
  sseClients.forEach(c => c.write(msg));
}

// ── Auto-poll every 8 minutes (1 resin = 8 min recovery) ──────
let lastState    = null;
let lastPollTime = null;

async function pollResin() {
  if (!isConfigured()) return;
  try {
    const r = await axios.get(
      `${BASE_URL}/game_record/genshin/api/dailyNote`,
      {
        params:  { server: GS_SERVER, role_id: GS_UID },
        headers: buildHeaders(),
        timeout: 10000,
      }
    );
    if (r.data.retcode !== 0) {
      console.warn(`[poll] API error ${r.data.retcode}: ${r.data.message}`);
      return;
    }
    const d = r.data.data;
    const expedFinished = (d.expeditions || []).filter(e => e.status === 'Finished').length;

    const state = {
      type:                'genshin_state',
      resin:               d.current_resin,
      resinMax:            d.max_resin,
      resinPct:            Math.round((d.current_resin / d.max_resin) * 100),
      dailyDone:           d.finished_task_num,
      dailyTotal:          d.total_task_num,
      expeditionsFinished: expedFinished,
      expeditionsTotal:    (d.expeditions || []).length,
      timestamp:           Date.now(),
    };

    // Alert flags for Lion Browser MENTE calculation
    if (d.current_resin >= 155) state.alert = 'RESIN_OVERFLOW';
    if (d.finished_task_num >= d.total_task_num) state.dailyComplete = true;
    if (expedFinished > 0) state.expeditionReady = true;

    lastState    = state;
    lastPollTime = Date.now();
    broadcast(state);

    console.log(
      `[poll] resin ${state.resin}/${state.resinMax} (${state.resinPct}%)` +
      ` | daily ${state.dailyDone}/${state.dailyTotal}` +
      ` | expeds ${state.expeditionsFinished}/${state.expeditionsTotal}` +
      (state.alert ? ` | ⚠ ${state.alert}` : '')
    );
  } catch (e) {
    console.error('[poll error]', e.message);
  }
}

const POLL_INTERVAL_MS = 8 * 60 * 1000; // 8 minutes
setInterval(pollResin, POLL_INTERVAL_MS);
pollResin(); // initial fetch on start

// ── Start ──────────────────────────────────────────────────────
app.listen(PORT, () => {
  console.log(`\n🌿 Genshin Proxy  http://localhost:${PORT}`);
  console.log(`   Auth : ${isConfigured() ? '✓ configured' : '✗ NOT CONFIGURED — cp .env.example .env'}`);
  console.log(`   UID  : ${GS_UID ? GS_UID.slice(0,3)+'***' : 'NOT SET'}`);
  console.log(`   Poll : every ${POLL_INTERVAL_MS / 60000} min\n`);
  console.log('  GET /status      health + last poll');
  console.log('  GET /resin       resin, dailies, expeditions');
  console.log('  GET /gacha       wish history (needs ?authkey=)');
  console.log('  GET /characters  character list');
  console.log('  GET /events      SSE real-time stream\n');
});
