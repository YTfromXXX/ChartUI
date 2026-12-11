// Fairylife NUI — ハニーバニー Task Companion
const fairyCtx = document.getElementById('fairy-canvas').getContext('2d');
let fairyPhase = 0, fairyRaf = null;

// Draw animated fairy orb
function drawFairy() {
  const c = fairyCtx, cx = 26, cy = 26;
  c.clearRect(0,0,52,52);
  // Glow
  const g = c.createRadialGradient(cx,cy,0,cx,cy,22);
  g.addColorStop(0,'rgba(255,159,223,0.9)');
  g.addColorStop(0.5,'rgba(255,159,223,0.4)');
  g.addColorStop(1,'rgba(255,159,223,0)');
  c.beginPath(); c.arc(cx,cy,22,0,Math.PI*2);
  c.fillStyle=g; c.fill();
  // Core
  c.beginPath(); c.arc(cx,cy,8,0,Math.PI*2);
  c.fillStyle='#ff9fdf'; c.fill();
  // Wings
  const wa = fairyPhase * 0.08;
  c.save(); c.translate(cx,cy);
  c.beginPath(); c.ellipse(-13,-4+Math.sin(wa)*3,10,6,Math.PI*0.3,0,Math.PI*2);
  c.fillStyle='rgba(220,240,255,0.5)'; c.fill();
  c.beginPath(); c.ellipse(13,-4+Math.sin(wa+Math.PI)*3,10,6,-Math.PI*0.3,0,Math.PI*2);
  c.fill(); c.restore();
  // Sparkle
  for (let i=0; i<3; i++) {
    const a = fairyPhase*0.05 + i*2.1;
    const r = 18+Math.sin(fairyPhase*0.03+i)*3;
    c.beginPath(); c.arc(cx+Math.cos(a)*r, cy+Math.sin(a)*r, 1.5, 0, Math.PI*2);
    c.fillStyle=i===0?'#f5c518':i===1?'#00e5cc':'#ff9fdf'; c.fill();
  }
  fairyPhase++;
  fairyRaf = requestAnimationFrame(drawFairy);
}
drawFairy();
document.getElementById('fairy-orb').onclick = () => {
  fetch('https://fairylife/toggle_from_nui', {method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
};

function renderTasks(tasks, done, total) {
  const list = document.getElementById('task-list');
  list.innerHTML = '';
  tasks.forEach(t => {
    const row = document.createElement('div');
    row.className = 'task-row' + (t.done ? ' done' : '');
    row.innerHTML = `<div class="task-check">${t.done ? '✓' : ''}</div>
      <span class="task-name">${t.name}</span>
      <span class="task-phase">${t.phase}</span>`;
    if (!t.done) row.onclick = () => completeTask(t.id);
    list.appendChild(row);
  });
  const pct = total > 0 ? (done / total) * 100 : 0;
  document.getElementById('fl-bar').style.width = pct + '%';
  document.getElementById('fl-pct').textContent = `${done}/${total}`;
}

function completeTask(id) {
  fetch('https://fairylife/completeTask', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ id })
  });
}

function closePanel() {
  fetch('https://fairylife/close', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'
  });
}

const phases = { ACTION:'ph-action', MEETING:'ph-meeting', UPDATE:'ph-update' };

window.addEventListener('message', e => {
  const d = e.data;
  if (!d?.type) return;

  if (d.type === 'TOGGLE') {
    document.getElementById('fairy-panel').classList.toggle('hidden', !d.visible);
  }

  if (d.type === 'FAIRY_UPDATE') {
    renderTasks(d.tasks, d.done, d.total);
  }

  if (d.type === 'PHASE_CHANGE') {
    Object.values(phases).forEach(id => document.getElementById(id)?.classList.remove('active'));
    const pid = phases[d.phase];
    if (pid) document.getElementById(pid)?.classList.add('active');
  }
});
