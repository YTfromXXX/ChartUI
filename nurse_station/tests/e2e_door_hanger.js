// End-to-end script run by tests/test_door_hanger.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
(async () => {
  const pages = JSON.parse(process.argv[2]);   // [{file, rest, back}]
  const b = await chromium.launch();
  const out = [];
  for (const p of pages) {
    const pg = await b.newPage({ viewport: { width: 430, height: 900 }, deviceScaleFactor: 1 });
    const errs = [], reqs = [];
    pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!u.startsWith('file:') && !u.startsWith('data:') && !u.startsWith('blob:')) reqs.push(u); });
    await pg.goto('file://' + p.file);
    const r = { file: p.file.split('/').pop() };
    r.before = await pg.locator('svg.door').count();
    await pg.locator('button', { hasText: new RegExp('^' + p.rest + '$') }).first().click();
    r.during = await pg.locator('.rest svg.door').count();
    r.label = await pg.locator('.rest svg.door').getAttribute('aria-label');
    r.href = await pg.locator('.rest svg.door use').getAttribute('href');
    r.box = await pg.locator('.rest svg.door').boundingBox();
    r.message = await pg.locator('.rest').innerText();
    r.styleAttrsWhileResting = await pg.evaluate(() => Array.from(document.querySelectorAll('[style]')).filter(e => e.id !== 'bg').length);
    await pg.locator('button', { hasText: new RegExp('^' + p.back + '$') }).first().click();
    r.after = await pg.locator('svg.door').count();
    r.errs = errs; r.externalRequests = reqs;
    if (p.shot) await pg.screenshot({ path: p.shot });
    out.push(r);
    await pg.close();
  }
  console.log(JSON.stringify(out));
  await b.close();
})();
