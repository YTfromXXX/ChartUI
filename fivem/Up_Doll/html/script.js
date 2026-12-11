// UpDoll NUI — AI Wig Generator
let wigs = [], selectedId = null, suggestedId = null;
const previewCtx = document.getElementById('wig-preview').getContext('2d');

function drawWigPreview(wig) {
  const c = previewCtx;
  c.clearRect(0,0,120,140);
  // Head silhouette
  c.beginPath(); c.ellipse(60,75,30,38,0,0,Math.PI*2);
  c.fillStyle='rgba(60,40,80,0.6)'; c.fill();
  c.strokeStyle='rgba(160,109,255,0.4)'; c.lineWidth=1; c.stroke();
  // Wig shape
  if (wig) {
    c.beginPath();
    c.ellipse(60,52,34,22,0,Math.PI,Math.PI*2);
    c.fillStyle = wig.color + 'cc';
    c.shadowBlur=12; c.shadowColor=wig.color; c.fill(); c.shadowBlur=0;
    // Strands
    for (let i = 0; i < 5; i++) {
      const x = 32 + i*14, len = 15 + Math.sin(i*1.3)*8;
      c.beginPath(); c.moveTo(x,64); c.lineTo(x-3,64+len);
      c.strokeStyle=wig.color+'88'; c.lineWidth=1.5; c.stroke();
    }
  }
  // Face features
  c.beginPath(); c.ellipse(50,78,4,3,0,0,Math.PI*2);
  c.fillStyle='rgba(255,255,255,0.3)'; c.fill();
  c.beginPath(); c.ellipse(70,78,4,3,0,0,Math.PI*2); c.fill();
  // Neckline
  c.beginPath(); c.moveTo(44,110); c.lineTo(60,118); c.lineTo(76,110);
  c.strokeStyle='rgba(160,109,255,0.3)'; c.lineWidth=1; c.stroke();
}

function renderGrid() {
  const grid = document.getElementById('wig-grid');
  grid.innerHTML = '';
  wigs.forEach(w => {
    const card = document.createElement('div');
    card.className = 'wig-card' +
      (w.id === selectedId ? ' selected' : '') +
      (w.id === suggestedId ? ' suggested' : '');
    card.innerHTML = `<div class="wc-swatch" style="background:${w.color}"></div>
      <div class="wc-name">${w.name}</div>
      <div class="wc-tier">Lv${w.cover_tier}</div>`;
    card.onclick = () => selectWig(w.id);
    grid.appendChild(card);
  });
}

function selectWig(id) {
  selectedId = id;
  const wig = wigs.find(w => w.id === id);
  if (!wig) return;
  renderGrid();
  drawWigPreview(wig);
  document.getElementById('preview-name').textContent = wig.name;
  document.getElementById('preview-tier').textContent = `COVER TIER: Lv${wig.cover_tier}`;
  document.getElementById('btn-apply').disabled = false;
}

function applySelected() {
  if (!selectedId) return;
  fetch('https://Up_Doll/applyWig', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ id: selectedId })
  });
}

function restoreOriginal() {
  fetch('https://Up_Doll/restore', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'
  });
}

function closePanel() {
  fetch('https://Up_Doll/close', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'
  });
}

window.addEventListener('message', e => {
  const d = e.data;
  if (!d?.type) return;

  if (d.type === 'TOGGLE') {
    document.getElementById('updoll-panel').classList.toggle('hidden', !d.visible);
    if (d.visible) drawWigPreview(null);
  }

  if (d.type === 'CATALOG_LOAD') {
    wigs = d.wigs || [];
    if (d.active) selectedId = d.active.id;
    renderGrid();
    if (d.active) { drawWigPreview(d.active); document.getElementById('btn-apply').disabled = false; }
  }

  if (d.type === 'WIG_APPLIED') {
    const w = d.wig;
    document.getElementById('preview-name').textContent = `✓ ${w.name}`;
    document.getElementById('preview-tier').textContent = `APPLIED — Lv${w.cover_tier}`;
  }

  if (d.type === 'WIG_RESTORED') {
    selectedId = null;
    renderGrid();
    drawWigPreview(null);
    document.getElementById('preview-name').textContent = '— ORIGINAL —';
    document.getElementById('preview-tier').textContent = '';
    document.getElementById('btn-apply').disabled = true;
  }

  if (d.type === 'WIG_SUGGEST') {
    if (d.wig) {
      suggestedId = d.wig.id;
      renderGrid();
      document.getElementById('suggest-box').classList.remove('hidden');
      document.getElementById('suggest-name').textContent = d.wig.name;
    }
  }
});
