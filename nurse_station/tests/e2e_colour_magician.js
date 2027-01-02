const { chromium } = require('playwright');
(async () => {
  const file = process.argv[2], shot = process.argv[3], correct = process.argv[4], wrong = process.argv[5];
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 430, height: 900 } });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
  await pg.goto('file://' + file);
  const o = {};
  o.mix = [];
  for (const [a, c] of [['もも', 'あお'], ['あお', 'きいろ'], ['きいろ', 'みどり']]) {
    await pg.locator('button', { hasText: a }).first().click();
    await pg.locator('button', { hasText: c }).first().click();
    o.mix.push(await pg.locator('p.res').innerText());
    await pg.locator('button', { hasText: 'まぜてみる' }).click();
  }
  await pg.locator('button', { hasText: 'いろあて' }).click();
  o.quizButtons = await pg.locator('button', { hasText: ' + ' }).count();
  await pg.locator('button', { hasText: wrong }).click();
  o.wrongMsg = await pg.locator('.msg').innerText();
  await pg.locator('button', { hasText: correct }).click();
  o.rightMsg = await pg.locator('.msg').innerText();
  o.next = await pg.locator('button', { hasText: 'つぎの いろ' }).count();
  if (shot) { await pg.locator('button', { hasText: 'まぜてみる' }).click(); await pg.locator('button', { hasText: 'もも' }).first().click(); await pg.locator('button', { hasText: 'きいろ' }).first().click(); await pg.screenshot({ path: shot, fullPage: false }); }
  await pg.locator('button', { hasText: 'やすむ' }).click();
  o.door = await pg.locator('.rest svg.door').count();
  await pg.locator('button', { hasText: 'もどる' }).click();
  o.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
