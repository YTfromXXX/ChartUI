const { chromium } = require('playwright');
(async () => {
  const sug = process.argv[2], market = process.argv[3], travel = process.argv[4];
  const b = await chromium.launch();
  const errs = [], reqs = [];
  const open = async (f) => { const pg = await b.newPage({ viewport: { width: 430, height: 900 } });
    pg.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GL Driver Message/.test(m.text())) errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
    await pg.goto('file://' + f); return pg; };
  const o = {};
  const stamp = async (pg) => { const st = pg.locator('button', { hasText: 'しらべた ことに する' }); if (await st.count()) await st.click(); };
  // 1. play the sugoroku: stamp the start square, then roll and stamp ten times
  const s1 = await open(sug);
  o.links = [await s1.locator('a', { hasText: 'めんぜい' }).getAttribute('href'), await s1.locator('a', { hasText: '旅行記' }).getAttribute('href')];
  await stamp(s1);
  for (let i = 0; i < 10; i++) { await s1.locator('button', { hasText: 'さいころを ふる' }).click(); await stamp(s1); }
  o.status1 = await s1.locator('p', { hasText: /^手数 \d+/ }).innerText();
  await s1.locator('button', { hasText: 'コードを つくる' }).click();
  o.code1 = await s1.locator('textarea[readonly]').inputValue();
  // 2. the market reads it (the wallet is the sugoroku's points), buys one notebook, makes a code
  const m = await open(market);
  o.marketLinkToSug = await m.locator('a', { hasText: 'すごろく' }).getAttribute('href');
  await m.locator('textarea[aria-label="もらった コード"]').fill(o.code1);
  await m.locator('button', { hasText: 'よみこむ' }).click();
  o.marketPoints = await m.locator('p.pts').innerText();
  await m.locator('.item', { hasText: 'みどりいろの ノート' }).locator('button', { hasText: 'かごに いれる' }).click();
  await m.locator('button', { hasText: 'かいものを おわる' }).click();
  o.marketPointsAfter = await m.locator('p.pts').innerText();
  await m.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.code2 = await m.locator('textarea[readonly]').last().inputValue();
  // 3. a fresh sugoroku page reads the market's code: same position, same stamps, the wallet after the purchase
  const s2 = await open(sug);
  await s2.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await s2.locator('button', { hasText: 'よみこむ' }).click();
  o.status2 = await s2.locator('p', { hasText: /^手数 \d+/ }).innerText();
  o.here2 = await s2.locator('.sq.here').innerText();
  o.done2 = await s2.locator('.sq.done').count();
  o.card2 = await s2.locator('.panel .panel h2').innerText();
  await s2.locator('button', { hasText: 'さいころを ふる' }).click();
  await stamp(s2);
  o.status3 = await s2.locator('p', { hasText: /^手数 \d+/ }).innerText();
  // a broken code changes nothing
  const before = await s2.locator('p', { hasText: /^手数 \d+/ }).innerText();
  await s2.locator('textarea[aria-label="もらった コード"]').fill(o.code2.slice(0, -1) + (o.code2.endsWith('0') ? '1' : '0'));
  await s2.locator('button', { hasText: 'よみこむ' }).click();
  o.brokenMsg = await s2.locator('p.lmsg').innerText();
  o.unchanged = (await s2.locator('p', { hasText: /^手数 \d+/ }).innerText()) === before;
  // 4. the travel page shows the progress and the bag
  const t = await open(travel);
  o.travelLink = await t.locator('a', { hasText: 'すごろく' }).getAttribute('href');
  await t.locator('button', { hasText: 'メモリーカード' }).click();
  o.rumBefore = await t.locator('p.rumline').innerText();
  await t.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await t.locator('button', { hasText: 'よみこむ' }).click();
  o.rumAfter = await t.locator('p.rumline').innerText();
  o.bagLine = await t.locator('p.bagline').innerText();
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
