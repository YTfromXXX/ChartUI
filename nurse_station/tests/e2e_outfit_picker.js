const { chromium } = require('playwright');
(async () => {
  const outfit = process.argv[2], travel = process.argv[3], dash = process.argv[4];
  const b = await chromium.launch();
  const errs = [], reqs = [];
  const open = async (f) => { const pg = await b.newPage({ viewport: { width: 430, height: 1000 } });
    pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
    await pg.goto('file://' + f); return pg; };
  const o = {};
  // 1. the dashboard makes a code with a wig (big bow, a hue), the travel page adds a face type
  const d = await open(dash);
  await d.locator('.pads button', { hasText: '大きなリボン' }).click();
  await d.locator('.keys button').nth(5).click();
  await d.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.code0 = await d.locator('textarea[readonly]').inputValue();
  const t = await open(travel);
  o.outfitLink = await t.locator('a', { hasText: 'ふく' }).getAttribute('href');
  await t.locator('button', { hasText: 'メモリーカード' }).click();
  await t.locator('textarea[aria-label="もらった コード"]').fill(o.code0);
  await t.locator('button', { hasText: 'よみこむ' }).click();
  await t.locator('button', { hasText: 'ハニカム' }).click();
  await t.locator('g.hex[aria-label="ハート型"]').click();
  o.travelOutfitBefore = await t.locator('p.outfitline').innerText();
  await t.locator('button', { hasText: 'メモリーカード' }).click();
  await t.locator('button', { hasText: 'コードを つくる' }).click();
  o.code1 = await t.locator('textarea[readonly]').inputValue();
  // 2. the outfit page reads it
  const p = await open(outfit);
  o.pageLinks = [await p.locator('a', { hasText: 'ダッシュボード' }).getAttribute('href'), await p.locator('a', { hasText: '旅行記' }).getAttribute('href')];
  o.defaultLabel = await p.locator('#pv').getAttribute('aria-label');
  await p.locator('textarea[aria-label="もらった コード"]').fill(o.code1);
  await p.locator('button', { hasText: 'よみこむ' }).click();
  o.importMsg = await p.locator('p.lmsg').innerText();
  o.label1 = await p.locator('#pv').getAttribute('aria-label');
  o.faceD = await p.locator('#face').getAttribute('d');
  o.wigFront = await p.locator('#wigfront > *').count();
  o.wigBack = await p.locator('#wigback').count();
  o.bodyParts0 = await p.locator('#body > *').count();
  // choose the long coat, a long scarf, a flower crown, two hues
  await p.locator('button', { hasText: 'ロング コート' }).click();
  await p.locator('button', { hasText: 'ながい マフラー' }).click();
  await p.locator('button', { hasText: '花かんむり' }).click();
  await p.locator('input[aria-label="ふくの いろ"]').fill('120');
  await p.locator('input[aria-label="マフラーと かざりの いろ"]').fill('20');
  o.bodyParts1 = await p.locator('#body > *').count();
  o.coatFill = await p.locator('#body > path').first().getAttribute('fill');
  o.scarfParts = await p.locator('#scarf > *').count();
  o.extraParts = await p.locator('#extra > *').count();
  o.label2 = await p.locator('#pv').getAttribute('aria-label');
  // every outfit, scarf and ornament can be selected and drawn
  const counts = [];
  for (const c of ['ワンピース', 'ロング コート', '葉の マント', 'ジャケットと パンツ', 'ふわふわ スカート', 'ローブ']) { await p.locator('button', { hasText: c }).first().click(); counts.push(await p.locator('#body > *').count()); }
  o.coatCounts = counts;
  await p.locator('button', { hasText: 'ロング コート' }).click();
  await p.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.code2 = await p.locator('textarea[readonly]').last().inputValue();
  // a broken code changes nothing
  await p.locator('textarea[aria-label="もらった コード"]').fill(o.code2.slice(0, -1) + (o.code2.endsWith('0') ? '1' : '0'));
  await p.locator('button', { hasText: 'よみこむ' }).click();
  o.brokenMsg = await p.locator('p.lmsg').innerText();
  o.labelAfterBroken = await p.locator('#pv').getAttribute('aria-label');
  // 3. the travel page reads the outfit
  const t2 = await open(travel);
  await t2.locator('button', { hasText: 'メモリーカード' }).click();
  await t2.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await t2.locator('button', { hasText: 'よみこむ' }).click();
  await t2.locator('button', { hasText: 'ハニカム' }).click();
  o.travelOutfitAfter = await t2.locator('p.outfitline').innerText();
  o.travelWig = await t2.locator('p.wigline').innerText();
  o.travelFace = await t2.locator('g.hex.sel').getAttribute('aria-label');
  // 4. rest
  await p.locator('button', { hasText: 'やすむ' }).first().click();
  o.door = await p.locator('.rest svg.door').count();
  await p.locator('button', { hasText: 'もどる' }).click();
  o.styleAttrs = await p.evaluate(() => document.querySelectorAll('[style]').length);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
