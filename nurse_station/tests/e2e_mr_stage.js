const { chromium } = require('playwright');
(async () => {
  const file = process.argv[2], travel = process.argv[3], code = process.argv[4];
  const b = await chromium.launch();
  const errs = [], reqs = [];
  const open = async (f) => { const pg = await b.newPage({ viewport: { width: 430, height: 1200 } });
    pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
    await pg.goto('file://' + f); return pg; };
  const o = {};
  const p = await open(file);
  o.links = await p.locator('a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  o.count0 = await p.locator('p.count').innerText();
  o.defaultRoom = await p.locator('#pv').getAttribute('aria-label');
  o.minis0 = await p.locator('svg.mini').count();
  await p.locator('textarea[aria-label="もらった コード"]').fill(code);
  await p.locator('button', { hasText: 'よみこむ' }).click();
  o.importMsg = await p.locator('p.lmsg').innerText();
  o.count1 = await p.locator('p.count').innerText();
  o.room1 = await p.locator('#pv').getAttribute('aria-label');
  o.faceD = await p.locator('#face').getAttribute('d');
  o.steps1 = await p.locator('ol.steps li').allInnerTexts();
  for (const [i, m] of ['あさ', 'ゆうがた', 'よる'].entries()) { await p.locator('button', { hasText: new RegExp('^' + m + '$') }).click(); o['mood' + i] = await p.locator('.room').getAttribute('class'); }
  await p.locator('button', { hasText: 'MR の 部屋で ためす' }).click();
  o.count2 = await p.locator('p.count').innerText();
  o.stageBefore = await p.locator('svg.mini').count();
  await p.locator('button', { hasText: 'ステージに あげる' }).click();
  o.minis = await p.locator('svg.mini').count();
  o.count3 = await p.locator('p.count').innerText();
  o.mid0 = await p.locator('p.mid').innerText();
  await p.locator('button', { hasText: 'つぎの ウィッグ' }).click();
  o.mid1 = await p.locator('p.mid').innerText();
  await p.locator('button', { hasText: 'まえの ウィッグ' }).click(); await p.locator('button', { hasText: 'まえの ウィッグ' }).click();
  o.mid2 = await p.locator('p.mid').innerText();
  o.miniLabels = await p.locator('svg.mini').evaluateAll(s => s.map(x => x.getAttribute('aria-label')));
  o.dupIds = await p.evaluate(() => { const ids = Array.from(document.querySelectorAll('[id]')).map(e => e.id); return ids.length - new Set(ids).size; });
  for (let i = 0; i < 3; i++) await p.locator('button', { hasText: 'はくしゅ' }).click();
  o.applause = await p.locator('span.applause').innerText();
  await p.locator('button', { hasText: 'やすんで ふりかえる' }).click();
  o.count4 = await p.locator('p.count').innerText();
  o.summary = await p.locator('p.summary').innerText();
  await p.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.code2 = await p.locator('textarea[readonly]').last().inputValue();
  // a broken code changes nothing
  await p.locator('textarea[aria-label="もらった コード"]').fill(o.code2.slice(0, -1) + (o.code2.endsWith('0') ? '1' : '0'));
  await p.locator('button', { hasText: 'よみこむ' }).click();
  o.brokenMsg = await p.locator('p.lmsg').innerText();
  o.countAfterBroken = await p.locator('p.count').innerText();
  // a fresh page resumes from the new code
  const q = await open(file);
  await q.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await q.locator('button', { hasText: 'よみこむ' }).click();
  o.resumed = await q.locator('p.count').innerText();
  o.resumedStageHidden = await q.locator('svg.mini').count();      // staged is true: the line-up shows at once
  // the travel page shows the same count
  const t = await open(travel);
  o.travelBefore = await t.locator('p.stageline').innerText();
  o.travelLink = await t.locator('a', { hasText: 'ステージ' }).getAttribute('href');
  await t.locator('button', { hasText: 'メモリーカード' }).click();
  await t.locator('textarea[aria-label="もらった コード"]').fill(o.code2);
  await t.locator('button', { hasText: 'よみこむ' }).click();
  await t.locator('button', { hasText: 'ハニカム' }).click();
  o.travelAfter = await t.locator('p.stageline').innerText();
  // rest
  await p.locator('button', { hasText: 'やすむ' }).first().click();
  o.door = await p.locator('.rest svg.door').count();
  await p.locator('button', { hasText: 'もどる' }).click();
  o.styleAttrs = await p.evaluate(() => document.querySelectorAll('[style]').length);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
