// HDNA Browser NUI script
const PAGES = {
  amagi:    { url:'hdna://amagi-precision.qpu',  src:'pages/amagi.html',    bpm:108 },
  hbei:     { url:'hdna://humanbody-exe.ind',    src:'pages/hbei.html',     bpm:90  },
  idm:      { url:'hdna://idm-club.catalog',     src:'pages/idm.html',      bpm:108 },
  updoll:   { url:'hdna://up-doll.ai',           src:'pages/updoll.html',   bpm:126 },
  fairylife:{ url:'hdna://fairylife.hb',         src:'pages/fairylife.html',bpm:108 },
};

let currentPage = 'idm';
let history = ['idm'];
let histIdx = 0;
let bkOpen = false;

function navigate(pageId) {
  if (!PAGES[pageId]) return;
  currentPage = pageId;
  // History
  history = history.slice(0, histIdx + 1);
  history.push(pageId);
  histIdx = history.length - 1;
  _apply(pageId);
  // Report to Lua
  fetch('https://hdna_browser/navigate', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ page: pageId })
  });
}

function _apply(pageId) {
  const p = PAGES[pageId];
  document.getElementById('page-frame').src = p.src;
  document.getElementById('url-host').textContent = p.url.replace('hdna://', '');
  document.getElementById('status-bpm').textContent = `BPM: ${p.bpm}`;
  // Tabs
  Object.keys(PAGES).forEach(id => {
    const t = document.getElementById('tab-' + id);
    if (t) t.classList.toggle('active', id === pageId);
  });
  document.getElementById('btn-back').style.opacity = histIdx > 0 ? '1' : '0.3';
  document.getElementById('btn-fwd').style.opacity  = histIdx < history.length - 1 ? '1' : '0.3';
}

function navBack() {
  if (histIdx > 0) { histIdx--; currentPage = history[histIdx]; _apply(currentPage); }
}
function navFwd() {
  if (histIdx < history.length - 1) { histIdx++; currentPage = history[histIdx]; _apply(currentPage); }
}
function reload() {
  const f = document.getElementById('page-frame');
  f.src = f.src;
}
function toggleBookmarks() {
  bkOpen = !bkOpen;
  document.getElementById('bk-drawer').classList.toggle('hidden', !bkOpen);
}
function closeBrowser() {
  fetch('https://hdna_browser/close', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'
  });
}

window.addEventListener('message', e => {
  const d = e.data;
  if (!d?.type) return;
  if (d.type === 'TOGGLE') {
    document.getElementById('browser').classList.toggle('hidden', !d.visible);
    if (d.visible) { _apply(currentPage); }
    else if (bkOpen) { bkOpen = false; document.getElementById('bk-drawer').classList.add('hidden'); }
  }
  if (d.type === 'NAVIGATE' && d.page) navigate(d.page);
});

// Init: open to IDM (investor's default)
_apply('idm');
