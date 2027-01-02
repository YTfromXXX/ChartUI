const { chromium } = require('playwright');
(async () => {
  const travel = process.argv[2], market = process.argv[3];
  const b = await chromium.launch();
  const errs = [], reqs = [];
  const open = async (f) => { const pg = await b.newPage({ viewport: { width: 430, height: 900 } });
    pg.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GL Driver Message.*ReadPixels|GL Driver Message.*no longer repeat/.test(m.text())) errs.push(m.text()); });   // the software renderer's performance notes about reading a kept drawing buffer are not page errors
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
    await pg.goto('file://' + f); return pg; };
  const o = {};
  // 1. the travel page makes a code (face, song) with no bag yet
  const t1 = await open(travel);
  o.travelLink = await t1.locator('a', { hasText: 'めんぜい' }).getAttribute('href');
  o.bagBefore = await (async () => { await t1.locator('button', { hasText: 'メモリーカード' }).click(); return t1.locator('p.bagline').innerText(); })();
  await t1.locator('button', { hasText: 'ハニカム' }).click();
  await t1.locator('g.hex[aria-label="ハート型"]').click();
  await t1.locator('button', { hasText: 'メモリーカード' }).click();
  await t1.locator('input[aria-label="曲の 名前"]').fill('夜に駆ける'); await t1.locator('button', { hasText: 'いれる' }).click();
  await t1.locator('button', { hasText: 'コードを つくる' }).click();
  o.code1 = await t1.locator('textarea[readonly]').inputValue();
  // 2. the market reads it, buys, and makes a new code
  const m = await open(market);
  o.marketLink = await m.locator('a', { hasText: '旅行記' }).getAttribute('href');
  await m.locator('textarea[aria-label="もらった コード"]').fill(o.code1);
  await m.locator('button', { hasText: 'よみこむ' }).click();
  o.importMsg = await m.locator('p.lmsg').innerText();
  o.pointsAfterImport = await m.locator('p.pts').innerText();        // no bag in the code: the market keeps its own 30
  const row = (n) => m.locator('.item', { hasText: n });
  for (let i = 0; i < 2; i++) await row('そらいろの ハンカチ').locator('button', { hasText: 'かごに いれる' }).click();
  await row('あおい ガラスの たま').locator('button', { hasText: 'かごに いれる' }).click();
  await m.locator('button', { hasText: 'かいものを おわる' }).click();
  await m.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.code2 = await m.locator('textarea[readonly]').last().inputValue();
  // a broken code changes nothing
  const before = await m.locator('p.pts').innerText();
  await m.locator('textarea[aria-label="もらった コード"]').fill(o.code2.slice(0, -1) + (o.code2.endsWith('0') ? '1' : '0'));
  await m.locator('button', { hasText: 'よみこむ' }).click();
  o.brokenMsg = await m.locator('p.lmsg').innerText();
  o.pointsAfterBroken = await m.locator('p.pts').innerText();
  o.pointsBefore = before;
  // 3. the travel page reads the new code
  const t2 = await open(travel);
  await t2.locator('button', { hasText: 'メモリーカード' }).click();
  await t2.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await t2.locator('button', { hasText: 'よみこむ' }).click();
  o.bagAfter = await t2.locator('p.bagline').innerText();
  o.songs = await t2.locator('ul.pl li').allInnerTexts();
  await t2.locator('button', { hasText: 'ハニカム' }).click();
  o.face = await t2.locator('g.hex.sel').getAttribute('aria-label');
  // 4. a new market page reads the same code and shows the bag
  const m2 = await open(market);
  await m2.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await m2.locator('button', { hasText: 'よみこむ' }).click();
  o.m2Points = await m2.locator('p.pts').innerText();
  o.m2Bag = await m2.locator('p.bag').innerText();
  // 5. links lead to the other page
  const t3 = await open(travel);
  await t3.locator('a', { hasText: 'めんぜい' }).click();
  o.navTo = t3.url().split('/').pop();
  await t3.locator('a', { hasText: '旅行記' }).click();
  o.navBack = t3.url().split('/').pop();
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
