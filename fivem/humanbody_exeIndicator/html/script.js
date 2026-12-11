// HbeI — Human body exe Indicator NUI
let evidenceItems = [];

function setBar(id, pct) {
  const el = document.getElementById(id);
  if (el) el.style.width = Math.min(100, Math.max(0, pct)) + '%';
}

window.addEventListener('message', e => {
  const d = e.data;
  if (!d?.type) return;

  if (d.type === 'TOGGLE') {
    document.getElementById('hbei-panel').classList.toggle('hidden', !d.visible);
  }

  if (d.type === 'HBEI_UPDATE') {
    // Health: GTA max health ~200 (100 base + 100), show as %
    setBar('bar-health', ((d.health - 100) / 100) * 100);
    document.getElementById('val-health').textContent = Math.max(0, d.health - 100);
    setBar('bar-stamina', d.stamina);
    document.getElementById('val-stamina').textContent = Math.floor(d.stamina);
    setBar('bar-armor', d.armor / 100 * 100);
    document.getElementById('val-armor').textContent = d.armor;

    const pct = d.progress * 100;
    setBar('inv-bar', pct);
    document.getElementById('inv-pct').textContent = (d.progress).toFixed(3);
    document.getElementById('evidence-count').textContent = `${d.evidence} items`;
    document.getElementById('mente-val').textContent = d.mente.toFixed(3);
    document.getElementById('fiku-label').textContent = `FIKU: ${d.fiku}`;
  }

  if (d.type === 'HBEI_MINI') {
    setBar('mini-bar', d.progress * 100);
    document.getElementById('mini-evidence').textContent = `◈${d.evidence}`;
  }

  if (d.type === 'EVIDENCE_FLASH') {
    evidenceItems.push(d.item || '?');
    // Add badge
    const list = document.getElementById('evidence-list');
    const badge = document.createElement('span');
    badge.style.cssText = 'font-size:8px;background:rgba(255,159,223,0.2);border:1px solid rgba(255,159,223,0.4);border-radius:4px;padding:1px 5px;color:#ff9fdf;';
    badge.textContent = `◈${d.item || 'item'}`;
    list.appendChild(badge);
    // Flash
    const flash = document.getElementById('evidence-flash');
    flash.textContent = `◈ 証拠取得: ${d.item || 'unknown'}`;
    flash.classList.remove('hidden');
    // Remove animation class and re-add to restart
    flash.style.animation = 'none';
    void flash.offsetWidth;
    flash.style.animation = '';
    setTimeout(() => flash.classList.add('hidden'), 1300);
  }
});

function closePanel() {
  fetch('https://humanbody_exeIndicator/close', {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: '{}'
  });
}
