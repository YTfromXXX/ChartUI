// AMAGI PRECISION SYSTEMS — QPU Clock NUI Script
// cure-S2-r58 | MilWatch × CLOCK natives bridge

const QPU_NODES = 12;
const QPU_EDGES = [[0,2],[1,4],[2,7],[3,8],[5,10],[6,11]];
const KERNEL_INSTANCES = [0,2,4,6,8,10,1];
const AMAGI_BONUS = 0.820;
const MW_COLS = ['#00e5cc','#a06dff','#f5c518','#ff9040','#3cffa0','#ff4060','#60b8ff','#ff9fdf','#c0ff60','#ff6060','#00e5cc','#a06dff'];

let clockState = { hours:0, minutes:0, seconds:0, mente:0, bpm:108 };
let gearAngles = new Float32Array(QPU_NODES);
let arenaActive = false;
let gateCount = 0;
let raf = null;

const canvas = document.getElementById('qpu-clock');
const ctx    = canvas.getContext('2d');
const W = 300, H = 300, CX = W/2, CY = H/2;

// ── Draw gear ────────────────────────────────────────────────────
function drawGear(cx, cy, r, teeth, angle, col, label, spokes) {
  const inner = r * 0.72;
  const toothW = (Math.PI * 2 / teeth) * 0.42;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(angle);

  // Teeth
  ctx.beginPath();
  for (let i = 0; i < teeth; i++) {
    const a0 = (i / teeth) * Math.PI * 2 - toothW;
    const a1 = (i / teeth) * Math.PI * 2 + toothW;
    const ar = ((i + 0.5) / teeth) * Math.PI * 2;
    ctx.lineTo(Math.cos(a0) * inner, Math.sin(a0) * inner);
    ctx.lineTo(Math.cos(ar) * r,     Math.sin(ar) * r);
    ctx.lineTo(Math.cos(a1) * inner, Math.sin(a1) * inner);
  }
  ctx.closePath();
  ctx.fillStyle = col + '33';
  ctx.strokeStyle = col;
  ctx.lineWidth = 1.1;
  ctx.fill();
  ctx.stroke();

  // Hub
  ctx.beginPath();
  ctx.arc(0, 0, inner * 0.38, 0, Math.PI * 2);
  ctx.strokeStyle = col + 'aa';
  ctx.lineWidth = 1;
  ctx.stroke();

  // Spokes
  for (let s = 0; s < spokes; s++) {
    const sa = (s / spokes) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(Math.cos(sa) * inner * 0.4, Math.sin(sa) * inner * 0.4);
    ctx.lineTo(Math.cos(sa) * inner * 0.88, Math.sin(sa) * inner * 0.88);
    ctx.strokeStyle = col + '66';
    ctx.lineWidth = 0.8;
    ctx.stroke();
  }

  // Pivot dot
  ctx.beginPath();
  ctx.arc(0, 0, 2.2, 0, Math.PI * 2);
  ctx.fillStyle = col;
  ctx.fill();

  // Label
  if (r >= 18 && label) {
    ctx.rotate(-angle);
    ctx.font = '6px Courier New';
    ctx.fillStyle = col + 'cc';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, 0, 0);
  }
  ctx.restore();
}

// ── Build gear layout (matches mwInit logic from pinkpop_widgets) ─
function buildGears() {
  const gears = [];
  const baseR = 28; // n > 8
  const baseTooth = 10;
  // Drive gear
  gears.push({ x:CX, y:CY, r:baseR, teeth:baseTooth, dir:1, col:MW_COLS[0], label:'QPU', spokes:4, edge:false });
  // Satellites
  for (let i = 0; i < QPU_NODES - 1; i++) {
    const a = (i / (QPU_NODES - 1)) * Math.PI * 2 + (Math.PI / (QPU_NODES - 1));
    const rSat = Math.max(13, Math.round(baseR * (0.38 + Math.sin(i * 1.9 + 0.8) * 0.22)));
    const teeth = Math.max(5, Math.round(rSat / baseR * baseTooth));
    const dist = baseR + rSat + 1.5;
    const dir = (i % 2 === 0) ? -1 : 1;
    // Is this node connected by QPU edge?
    const isEdge = QPU_EDGES.some(e => e[0] === i || e[1] === i);
    gears.push({
      x: CX + Math.cos(a) * dist,
      y: CY + Math.sin(a) * dist,
      r: rSat, teeth, dir,
      col: MW_COLS[(i + 1) % MW_COLS.length],
      label: KERNEL_INSTANCES.includes(i) ? `K${i}` : `N${i}`,
      spokes: i % 3 === 0 ? 3 : 2,
      edge: isEdge,
    });
  }
  return gears;
}

const GEARS = buildGears();

// ── Draw QPU edge connections ────────────────────────────────────
function drawEdges() {
  QPU_EDGES.forEach(([a, b]) => {
    const ga = GEARS[a + 1]; // +1 because index 0 is drive
    const gb = GEARS[b + 1];
    if (!ga || !gb) return;
    ctx.beginPath();
    ctx.moveTo(ga.x, ga.y);
    ctx.lineTo(gb.x, gb.y);
    ctx.strokeStyle = 'rgba(0,229,204,0.18)';
    ctx.lineWidth = 0.6;
    ctx.setLineDash([2, 3]);
    ctx.stroke();
    ctx.setLineDash([]);
  });
}

// ── Clock hands (hour / minute / second → QPU nodes) ─────────────
function drawClockHands(h, m, s) {
  const toRad = (val, max) => (val / max) * Math.PI * 2 - Math.PI / 2;
  const handTo = (angle, len, col, w) => {
    ctx.beginPath();
    ctx.moveTo(CX, CY);
    ctx.lineTo(CX + Math.cos(angle) * len, CY + Math.sin(angle) * len);
    ctx.strokeStyle = col;
    ctx.lineWidth = w;
    ctx.lineCap = 'round';
    ctx.stroke();
  };
  handTo(toRad(h % 12 + m / 60, 12), 42, '#f5c518cc', 2.4);
  handTo(toRad(m + s / 60, 60),       62, '#00e5cccc', 1.6);
  handTo(toRad(s, 60),                72, '#ff9fdf', 0.9);
  // Center pivot
  ctx.beginPath();
  ctx.arc(CX, CY, 3.5, 0, Math.PI * 2);
  ctx.fillStyle = '#fff';
  ctx.fill();
}

// ── Watch plate ───────────────────────────────────────────────────
function drawPlate() {
  const plateR = 132;
  const grad = ctx.createRadialGradient(CX, CY, 0, CX, CY, plateR);
  grad.addColorStop(0,   'rgba(0,20,40,0.72)');
  grad.addColorStop(0.7, 'rgba(0,10,20,0.85)');
  grad.addColorStop(1,   'rgba(0,5,15,0.95)');
  ctx.beginPath();
  ctx.arc(CX, CY, plateR, 0, Math.PI * 2);
  ctx.fillStyle = grad;
  ctx.fill();
  ctx.strokeStyle = 'rgba(0,229,204,0.22)';
  ctx.lineWidth = 1.2;
  ctx.stroke();

  // 12 tick marks
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
    const r0 = plateR - 10;
    const r1 = plateR - (i % 3 === 0 ? 20 : 14);
    ctx.beginPath();
    ctx.moveTo(CX + Math.cos(a) * r0, CY + Math.sin(a) * r0);
    ctx.lineTo(CX + Math.cos(a) * r1, CY + Math.sin(a) * r1);
    ctx.strokeStyle = i % 3 === 0 ? 'rgba(245,197,24,0.7)' : 'rgba(0,229,204,0.4)';
    ctx.lineWidth = i % 3 === 0 ? 1.4 : 0.8;
    ctx.stroke();
  }
}

// ── BPM arc ───────────────────────────────────────────────────────
function drawBPMarc(bpm) {
  const sweep = ((bpm - 90) / 50) * Math.PI * 2;
  ctx.beginPath();
  ctx.arc(CX, CY, 125, -Math.PI / 2, -Math.PI / 2 + sweep);
  ctx.strokeStyle = 'rgba(255,159,223,0.5)';
  ctx.lineWidth = 2.5;
  ctx.stroke();
}

// ── Main draw ─────────────────────────────────────────────────────
function draw() {
  ctx.clearRect(0, 0, W, H);
  drawPlate();
  drawEdges();
  drawBPMarc(clockState.bpm);

  const speed = (clockState.bpm / 60) * 0.015;
  GEARS.forEach((g, i) => {
    gearAngles[i] += speed * g.dir * (10 / g.teeth);
    drawGear(g.x, g.y, g.r, g.teeth, gearAngles[i], g.col, g.label, g.spokes);
  });

  drawClockHands(clockState.hours, clockState.minutes, clockState.seconds);
  raf = requestAnimationFrame(draw);
}

// ── NUI message handler ───────────────────────────────────────────
window.addEventListener('message', e => {
  const d = e.data;
  if (!d || !d.type) return;

  if (d.type === 'TOGGLE') {
    const panel = document.getElementById('clock-panel');
    if (d.visible) {
      panel.classList.remove('hidden');
      if (!raf) draw();
    } else {
      panel.classList.add('hidden');
      if (raf) { cancelAnimationFrame(raf); raf = null; }
    }
  }

  if (d.type === 'CLOCK_UPDATE') {
    clockState = d;
    document.getElementById('time-display').textContent =
      `${String(d.hours).padStart(2,'0')}:${String(d.minutes).padStart(2,'0')}:${String(d.seconds).padStart(2,'0')}`;
    document.getElementById('mente-display').textContent = `MENTE: ${d.mente.toFixed(3)}`;
    document.getElementById('bpm-display').textContent   = `BPM: ${d.bpm}`;
  }

  if (d.type === 'HELIX_START') {
    arenaActive = true;
    const as = document.getElementById('arena-status');
    as.classList.remove('hidden');
    document.getElementById('arena-label').textContent = '⬡ HELIX ARENA ACTIVE';
  }

  if (d.type === 'ARENA_STATUS') {
    if (d.active) {
      document.getElementById('arena-status').classList.remove('hidden');
      document.getElementById('arena-gates').textContent = `GATES: ${d.gates}/12`;
    }
  }

  if (d.type === 'HELIX_RESET') {
    arenaActive = false;
    document.getElementById('arena-status').classList.add('hidden');
  }
});

// ── Close button ──────────────────────────────────────────────────
function closeClock() {
  fetch(`https://amagi_precision/close`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({})
  });
}
