// End-to-end script run by tests/test_kids_clefs.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 420, height: 900 }, deviceScaleFactor: 1 });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) reqs.push(r.url()); });
  await pg.goto('file://' + process.argv[2]);
  const o = {};
  o.h2 = await pg.locator('h2').allInnerTexts();
  o.svgs = await pg.locator('svg:not([focusable])').count();          // the zero-size definitions svg (focusable="false") is not counted
  o.cards = await pg.locator('table td').count();
  o.alto = await pg.locator('p', { hasText: 'アルトきごうは' }).first().innerText();
  o.q1 = await pg.locator('.card p', { hasText: 'どこ?' }).innerText();
  await pg.locator('button', { hasText: 'こたえを みる' }).click();
  o.a1 = await pg.locator('p[aria-live]').innerText();
  await pg.locator('button', { hasText: 'つぎ' }).click();
  o.q2 = await pg.locator('.card p', { hasText: 'どこ?' }).innerText();
  await pg.locator('button', { hasText: 'こたえを みる' }).click();
  o.a2 = await pg.locator('p[aria-live]').innerText();
  await pg.locator('button', { hasText: 'やすむ' }).click();
  o.rest = await pg.locator('.rest').innerText();
  await pg.locator('button', { hasText: 'もどる' }).click();
  o.back = await pg.locator('.card p', { hasText: 'どこ?' }).innerText();
  o.text = await pg.locator('p', { hasText: 'オイラー' }).innerText();
  o.errs = errs; o.externalRequests = reqs;
  o.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  console.log(JSON.stringify(o));
  if (process.argv[3]) { await pg.locator('p', { hasText: 'オイラー' }).scrollIntoViewIfNeeded(); await pg.screenshot({ path: process.argv[3] }); }
  await b.close();
})();
