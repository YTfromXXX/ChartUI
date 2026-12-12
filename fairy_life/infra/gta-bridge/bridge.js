/**
 * FIKU — GTA Fairy Bridge
 * Receives GTA game state from FiveM server.lua via HTTP POST
 * Broadcasts to Lion Browser clients via WebSocket
 *
 * Setup:
 *   npm install && npm start
 *   Add to FiveM server.cfg: start gta-fairy-bridge
 */

'use strict';
require('dotenv').config();
const http    = require('http');
const express = require('express');
const { WebSocketServer, WebSocket } = require('ws');

const app  = express();
const PORT = parseInt(process.env.PORT || '7331');

app.use(express.json({ limit: '64kb' }));

// CORS
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') return res.sendStatus(200);
  next();
});

// ── State store ────────────────────────────────────────────────
let lastState    = null;
let lastReceived = null;

// CIV modifier → MENTE weight
const CIV_MOD = { red: 1.03, blue: 0.98, green: 1.00, gold: 0.96, purple: 1.06 };

function calcGTAMod(state) {
  let mod = 1.0;
  if (!state) return mod;

  // Money tiers
  if      (state.money >= 10_000_000) mod += 0.06;
  else if (state.money >=  1_000_000) mod += 0.03;
  else if (state.money >=    100_000) mod += 0.01;

  // Wanted level
  if (state.wanted === 0)              mod += 0.01;
  else if (state.wanted >= 4)          mod -= 0.04;
  else if (state.wanted >= 2)          mod -= 0.02;

  // Health
  const hp = Math.min(100, Math.max(0, state.health || 0));
  if (hp <= 20)       mod -= 0.06;
  else if (hp <= 50)  mod -= 0.02;
  else if (hp >= 90)  mod += 0.01;

  // Zone civilization bonus
  const civMod = CIV_MOD[state.civ] || 1.0;
  mod *= civMod;

  return Math.max(0.5, mod);
}

// ── HTTP /update — receives from FiveM server.lua ─────────────
app.post('/update', (req, res) => {
  const raw = req.body;
  if (!raw || typeof raw !== 'object') return res.status(400).json({ error: 'bad payload' });

  const state = {
    type:        'gta_state',
    health:      raw.health      ?? 100,
    armour:      raw.armour      ?? 0,
    wanted:      raw.wanted      ?? 0,
    money:       raw.money       ?? 0,
    x:           raw.x           ?? 0,
    y:           raw.y           ?? 0,
    z:           raw.z           ?? 0,
    zone:        raw.zone        ?? 'UNKNOWN',
    civ:         raw.civ         ?? 'green',
    inVehicle:   raw.inVehicle   ?? false,
    vehName:     raw.vehName     ?? '',
    vehSpeedKmh: raw.vehSpeedKmh ?? 0,
    vehClass:    raw.vehClass    ?? -1,
    playerName:  raw.playerName  ?? 'Player',
    playerCount: raw.playerCount ?? 1,
    ping:        raw.ping        ?? 0,
    gtaMod:      calcGTAMod(raw),
    timestamp:   Date.now(),
  };

  lastState    = state;
  lastReceived = Date.now();

  broadcast(state);
  res.json({ ok: true, clients: wss.clients.size });
});

// ── REST /state — latest snapshot ─────────────────────────────
app.get('/state', (req, res) => {
  res.json(lastState || { error: 'no data yet — waiting for FiveM' });
});

// ── REST /status ───────────────────────────────────────────────
app.get('/status', (req, res) => {
  res.json({
    ok:          true,
    wsClients:   wss.clients.size,
    lastReceived: lastReceived ? new Date(lastReceived).toISOString() : null,
    lastZone:    lastState?.zone ?? null,
    lastCiv:     lastState?.civ  ?? null,
    gtaMod:      lastState?.gtaMod ?? null,
    time:        new Date().toISOString(),
  });
});

// ── WebSocket ──────────────────────────────────────────────────
const server = http.createServer(app);
const wss    = new WebSocketServer({ server });

wss.on('connection', (ws, req) => {
  console.log(`[ws] client connected  (total: ${wss.clients.size})`);

  // Send current state immediately on connect
  if (lastState) {
    ws.send(JSON.stringify(lastState));
  } else {
    ws.send(JSON.stringify({ type: 'waiting', msg: 'GTA not connected yet' }));
  }

  ws.on('close', () => {
    console.log(`[ws] client disconnected (total: ${wss.clients.size})`);
  });

  ws.on('error', () => {}); // suppress unhandled errors
});

function broadcast(data) {
  const msg = JSON.stringify(data);
  wss.clients.forEach(client => {
    if (client.readyState === WebSocket.OPEN) client.send(msg);
  });
}

// Heartbeat — keep Lion Browser connections alive
setInterval(() => {
  wss.clients.forEach(ws => {
    if (ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: 'ping', t: Date.now() }));
    }
  });
}, 20000);

// ── Start ──────────────────────────────────────────────────────
server.listen(PORT, () => {
  console.log(`\n🏙  GTA Fairy Bridge`);
  console.log(`   WebSocket  ws://localhost:${PORT}      ← Lion Browser`);
  console.log(`   HTTP POST  http://localhost:${PORT}/update  ← FiveM server.lua\n`);
  console.log('  GET /status    health + WS clients');
  console.log('  GET /state     latest GTA snapshot');
  console.log('  POST /update   receive from FiveM\n');
});
