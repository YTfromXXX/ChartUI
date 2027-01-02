// End-to-end script run by tests/test_tarot_back.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 900, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!u.startsWith('file:') && !u.startsWith('data:')) reqs.push(u); });
  await pg.goto('file://' + process.argv[2]);
  const o = { spreads: [], uses: [] };
  const hrefs = () => pg.evaluate(() => Array.from(document.querySelectorAll('button.card use')).map(u => u.getAttribute('href')));
  o.symbols = await pg.evaluate(() => document.querySelectorAll('symbol[id^="back-"]').length);
  o.hasNef = await pg.evaluate(() => !!document.getElementById('nef'));
  o.uses.push(await hrefs());
  for (const [label, want] of [['いろつき', 'pop-0'], ['もよう(しろ)', 'pattern-mono'], ['もよう(いろ)', 'pattern-pop'], ['しろ と くろ', 'mono']]) {
    await pg.locator('button', { hasText: label }).first().click();
    o.uses.push(await hrefs());
  }
  await pg.locator('button', { hasText: 'いろつき' }).first().click();
  o.swatches = await pg.locator('button.sw').count();
  await pg.locator('button.sw').nth(5).click();
  o.afterSwatch = await hrefs();
  // flip cards: each click toggles; read the names for seeds 1, 2, 3
  for (let s = 0; s < 3; s++) {
    const names = [];
    for (let k = 0; k < 3; k++) { await pg.locator('button.card').nth(k).click(); }
    for (let k = 0; k < 3; k++) { names.push((await pg.locator('button.card').nth(k).getAttribute('aria-label'))); }
    o.spreads.push(names);
    if (s === 0) { await pg.locator('button.card').nth(0).click(); o.unflipped = await pg.locator('button.card').nth(0).getAttribute('aria-label'); await pg.locator('button.card').nth(0).click(); }
    await pg.locator('button', { hasText: 'ひきなおす' }).click();
  }
  o.afterAgain = await pg.locator('button.card').nth(0).getAttribute('aria-label');
  // the light family: the same designs on a paper-coloured card (colour 5 is too pale for paper, so the first allowed colour is used)
  o.light = [];
  await pg.locator('button', { hasText: 'あかるい カード' }).click();
  o.light.push(await hrefs());                                   // pop, colour 5 not allowed -> light-pop-0
  o.lightSwatches = await pg.locator('button.sw').count();
  await pg.locator('button.sw').nth(1).click();
  o.light.push(await hrefs());
  for (const label of ['もよう(しろ)', 'もよう(いろ)', 'しろ と くろ']) { await pg.locator('button', { hasText: label }).first().click(); o.light.push(await hrefs()); }
  await pg.locator('button', { hasText: 'くろい カード' }).click();
  o.light.push(await hrefs());
  await pg.locator('button', { hasText: '休む' }).click();
  o.rest = await pg.locator('.rest').innerText();
  await pg.locator('button', { hasText: '戻る' }).click();
  o.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
