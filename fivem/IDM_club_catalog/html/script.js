// IDM Club Catalog NUI — スーパーニンジャ cover system
let clubs = [], activeIndex = -1, transceiverOpen = false, signalRaf = null;

const sigCanvas = document.getElementById('signal-canvas');
const sigCtx = sigCanvas.getContext('2d');
let sigPhase = 0, sigBpm = 108;

function drawSignal() {
  sigCtx.clearRect(0, 0, 260, 60);
  sigCtx.beginPath();
  const freq = sigBpm / 60 * 2;
  for (let x = 0; x < 260; x++) {
    const y = 30 + Math.sin((x / 260) * Math.PI * 6 * freq + sigPhase) * 18 *
              Math.exp(-Math.pow((x / 260) - 0.5, 2) * 4);
    x === 0 ? sigCtx.moveTo(x, y) : sigCtx.lineTo(x, y);
  }
  sigCtx.strokeStyle = '#a06dff';
  sigCtx.lineWidth = 1.5;
  sigCtx.shadowBlur = 6;
  sigCtx.shadowColor = '#a06dff';
  sigCtx.stroke();
  sigCtx.shadowBlur = 0;
  sigPhase += 0.08;
  signalRaf = requestAnimationFrame(drawSignal);
}

function renderClubs() {
  const list = document.getElementById('club-list');
  list.innerHTML = '';
  clubs.forEach((c, i) => {
    const row = document.createElement('div');
    row.className = 'club-row' + (i === activeIndex ? ' active' : '');
    row.innerHTML = `<span class="club-bpm">${c.bpm}bpm</span>
      <span class="club-name">${c.name}</span>
      <span class="club-cover">${c.cover}</span>
      <span class="club-tier">Lv${c.tier}</span>`;
    row.onclick = () => selectClub(i);
    list.appendChild(row);
  });
}

function selectClub(i) {
  activeIndex = i;
  renderClubs();
  const c = clubs[i];
  document.getElementById('cover-status').textContent = `COVER: ${c.cover}`;
  document.getElementById('cover-status').style.color = '#a06dff';
  sigBpm = c.bpm;
  document.getElementById('signal-label').textContent = `BPM SYNC: ${c.bpm} | ${c.style.toUpperCase()}`;
  // Show cover badge
  const badge = document.getElementById('cover-badge');
  badge.textContent = `◈ ${c.cover} @ ${c.name}`;
  badge.classList.remove('hidden');
  // Notify Lua
  fetch('https://IDM_club_catalog/selectClub', {
    method: 'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ index: i + 1 })
  });
}

function toggleTransceiver() {
  transceiverOpen = !transceiverOpen;
  document.getElementById('transceiver-panel').classList.toggle('hidden', !transceiverOpen);
  if (transceiverOpen && !signalRaf) drawSignal();
  else if (!transceiverOpen && signalRaf) { cancelAnimationFrame(signalRaf); signalRaf = null; }
  fetch('https://IDM_club_catalog/openTransceiver', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'
  });
}

window.addEventListener('message', e => {
  const d = e.data;
  if (!d?.type) return;
  if (d.type === 'TOGGLE') {
    document.getElementById('catalog-panel').classList.toggle('hidden', !d.visible);
    if (!d.visible && signalRaf) { cancelAnimationFrame(signalRaf); signalRaf = null; }
  }
  if (d.type === 'CATALOG_LOAD') { clubs = d.clubs || []; renderClubs(); }
  if (d.type === 'COVER_ON') {
    const c = d.club;
    document.getElementById('cover-status').textContent = `COVER: ${c.cover}`;
    sigBpm = c.bpm;
  }
  if (d.type === 'TRANSCEIVER') {
    document.getElementById('transceiver-panel').classList.toggle('hidden', !d.open);
    if (d.open) { if (!signalRaf) drawSignal(); }
    else if (signalRaf) { cancelAnimationFrame(signalRaf); signalRaf = null; }
    if (d.club) sigBpm = d.club.bpm;
  }
});

function closePanel() {
  fetch('https://IDM_club_catalog/close', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'
  });
}
