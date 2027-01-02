const { chromium } = require('playwright');
(async () => {
  const travel = process.argv[2], dash = process.argv[3];
  const b = await chromium.launch();
  const errs = [], reqs = [];
  const open = async (f) => { const pg = await b.newPage({ viewport: { width: 430, height: 900 } });
    pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
    await pg.goto('file://' + f); return pg; };
  const o = {};
  // 1. the travel page makes a code with a face, a song, a hotel
  const t1 = await open(travel);
  o.travelLink = await t1.locator('a', { hasText: 'ダッシュボード' }).getAttribute('href');
  await t1.locator('g.hex[aria-label="ハート型"]').click();
  await t1.locator('button', { hasText: '旅の しおり' }).click();
  await t1.locator('input[type=text]').nth(0).fill('ホテル・ひばり');
  await t1.locator('button', { hasText: 'メモリーカード' }).click();
  await t1.locator('input[aria-label="曲の 名前"]').fill('夜に駆ける'); await t1.locator('button', { hasText: 'いれる' }).click();
  await t1.locator('button', { hasText: 'コードを つくる' }).click();
  o.code1 = await t1.locator('textarea[readonly]').inputValue();
  // 2. the dashboard reads it, chooses a wig, makes a new code
  const d = await open(dash);
  o.dashLink = await d.locator('a', { hasText: '旅行記' }).getAttribute('href');
  await d.locator('textarea[aria-label="もらった コード"]').fill(o.code1);
  await d.locator('button', { hasText: 'よみこむ' }).click();
  o.dashImportMsg = await d.locator('p.msg').innerText();
  await d.locator('.pads button', { hasText: '花かざり' }).click();
  await d.locator('.keys button').nth(7).click();
  await d.locator('input[aria-label="おおきさ"]').fill('90');
  await d.locator('button', { hasText: 'おきにいり' }).click();
  await d.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.code2 = await d.locator('textarea[readonly]').inputValue();
  // a broken code changes nothing on the dashboard
  const before = await d.locator('#pv').getAttribute('aria-label');
  await d.locator('textarea[aria-label="もらった コード"]').fill(o.code2.slice(0, -1) + (o.code2.endsWith('0') ? '1' : '0'));
  await d.locator('button', { hasText: 'よみこむ' }).click();
  o.brokenMsg = await d.locator('p.msg').innerText();
  o.previewUnchanged = (await d.locator('#pv').getAttribute('aria-label')) === before;
  // 3. the travel page reads the new code
  const t2 = await open(travel);
  await t2.locator('button', { hasText: 'メモリーカード' }).click();
  await t2.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await t2.locator('button', { hasText: 'よみこむ' }).click();
  await t2.locator('button', { hasText: 'ハニカム' }).click();
  o.wigLine = await t2.locator('p.wigline').innerText();
  o.face = await t2.locator('g.hex.sel').getAttribute('aria-label');
  await t2.locator('button', { hasText: 'メモリーカード' }).click();
  o.songs = await t2.locator('ul.pl li').allInnerTexts();
  // 4. the links lead to the other page
  const t3 = await open(travel);
  await t3.locator('a', { hasText: 'ダッシュボード' }).click();
  o.navTo = t3.url().split('/').pop();
  await t3.locator('a', { hasText: '旅行記' }).click();
  o.navBack = t3.url().split('/').pop();
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
