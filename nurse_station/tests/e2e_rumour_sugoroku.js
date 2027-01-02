const { chromium } = require('playwright');
function wav() { const n = 2400, b = Buffer.alloc(44 + n * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVE', 8); b.write('fmt ', 12); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(8000, 24); b.writeUInt32LE(16000, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); return b; }
(async () => {
  const file = process.argv[2], shot = process.argv[3];
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 430, height: 900 } });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GL Driver Message.*ReadPixels/.test(m.text())) errs.push(m.text()); });   // the test's own pixel read makes the driver warn; that is not the page's
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
  await pg.goto('file://' + file);
  const o = {};
  o.canvas = await pg.locator('canvas').count();
  // does the canvas hold a drawn sky? read a pixel from the window centre (dark frame pixel vs sky pixel)
  const px = async () => pg.evaluate(() => { const c = document.querySelector('canvas'); const t = document.createElement('canvas'); t.width = c.width; t.height = c.height; const x = t.getContext('2d', { willReadFrequently: true }); x.drawImage(c, 0, 0); const d = x.getImageData(c.width / 2, c.height / 2, 1, 1).data; const e = x.getImageData(2, 2, 1, 1).data; return [Array.from(d), Array.from(e)]; });
  o.px1 = await px();
  await pg.locator('input[aria-label="そらの じかん"]').fill('95');
  o.px2 = await pg.locator('canvas').count() ? await px() : null;
  o.caLabel = await pg.locator('svg.ca').getAttribute('aria-label');
  o.ring = await pg.locator('.sq').count();
  o.first = await pg.locator('.panel h2', { hasText: '1. ' }).count();
  o.wikiHref = await pg.locator('a', { hasText: 'Wikipedia' }).getAttribute('href');
  o.wikiRel = await pg.locator('a', { hasText: 'Wikipedia' }).getAttribute('rel');
  o.wikiTarget = await pg.locator('a', { hasText: 'Wikipedia' }).getAttribute('target');
  o.steps = [];
  for (let i = 0; i < 40; i++) {
    await pg.locator('button', { hasText: 'さいころを ふる' }).click();
    const h = await pg.locator('.panel .panel h2').innerText();
    o.steps.push(h);
    if (i % 2 === 0) { const st = pg.locator('button', { hasText: 'しらべた ことに する' }); if (await st.count()) await st.click(); else o.alreadyStamped = (o.alreadyStamped || 0) + 1; }   // a square already stamped on an earlier lap offers no second stamp
  }
  o.status = await pg.locator('p', { hasText: /^手数 \d+/ }).innerText();
  o.here = await pg.locator('.sq.here').count();
  o.done = await pg.locator('.sq.done').count();
  await pg.locator('input[type=file]').setInputFiles({ name: 'my.wav', mimeType: 'audio/wav', buffer: wav() });
  o.audioSrc = (await pg.locator('audio').getAttribute('src')) || '';
  o.audioPaused = await pg.locator('audio').evaluate(a => a.paused);
  if (shot) await pg.screenshot({ path: shot, fullPage: true });
  await pg.locator('button', { hasText: 'やすむ' }).click();
  o.door = await pg.locator('.rest svg.door').count();
  await pg.locator('button', { hasText: 'もどる' }).click();
  o.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
