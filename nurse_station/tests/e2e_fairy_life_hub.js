const { chromium } = require('playwright');
(async () => {
  const dir = process.argv[2], full = process.argv[3], nostage = process.argv[4];
  const b = await chromium.launch();
  const errs = [], reqs = [];
  const open = async (url) => { const pg = await b.newPage({ viewport: { width: 430, height: 1200 } });
    pg.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GL Driver Message/.test(m.text())) errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror ' + e.message));
    pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
    await pg.goto(url); return pg; };
  const o = {};
  // a) no code: plain links and a hint
  const h0 = await open('file://' + dir + '/fairy_life_hub.html');
  o.plainLinks = await h0.locator('ul.pages a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  o.hint = await h0.locator('.panel p.small', { hasText: 'コードを よみこむと' }).count();
  // b) paste the full code: the summary and the links that carry it
  await h0.locator('textarea[aria-label="もらった コード"]').fill(full);
  await h0.locator('button', { hasText: 'よみこむ' }).click();
  o.msg = await h0.locator('p.lmsg').innerText();
  o.now = await h0.locator('ul.now li').allInnerTexts();
  o.links = await h0.locator('ul.pages a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  // c) every travel page reads the code from its opening address and then drops it from the address
  const byFile = {};
  for (const f of ['fairy_travel_start', 'dashboard_decks', 'outfit_picker', 'mr_stage', 'rumour_sugoroku', 'hologram_duty_free']) {
    const href = o.links.find(l => l.startsWith(f + '.html'));
    byFile[f] = href;
    const pg = await open('file://' + dir + '/' + href);
    const r = { hashAfter: await pg.evaluate(() => location.hash) };
    if (f === 'fairy_travel_start') r.ind = await pg.locator('g.hex.sel').getAttribute('aria-label');
    if (f === 'dashboard_decks') r.ind = await pg.locator('.pads button.on').innerText();
    if (f === 'outfit_picker') r.ind = await pg.locator('#pv').getAttribute('aria-label');
    if (f === 'mr_stage') r.ind = await pg.locator('p.count').innerText();
    if (f === 'rumour_sugoroku') r.ind = await pg.locator('p', { hasText: /^手数 \d+/ }).innerText();
    if (f === 'hologram_duty_free') { r.ind = await pg.locator('p.pts').innerText(); r.bag = await pg.locator('p.bag').innerText(); }
    o['page_' + f] = r;
    await pg.close();
  }
  // d) a page hands its new code back to the entrance
  const s = await open('file://' + dir + '/mr_stage.html#code=' + nostage);
  o.stageStart = await s.locator('p.count').innerText();
  await s.locator('button', { hasText: 'MR の 部屋で ためす' }).click();
  await s.locator('button', { hasText: 'ステージに あげる' }).click();
  await s.locator('button', { hasText: 'やすんで ふりかえる' }).click();
  await s.locator('button', { hasText: 'コードを つくる' }).last().click();
  o.backHref = await s.locator('a', { hasText: '入口' }).getAttribute('href');
  await s.locator('a', { hasText: '入口' }).click();
  await s.waitForSelector('ul.now');
  o.hubAfter = await s.locator('ul.now li').allInnerTexts();
  o.hubHash = await s.evaluate(() => location.hash);
  // e) a broken code in the address changes nothing and says so
  const hb = await open('file://' + dir + '/fairy_life_hub.html#code=' + full.slice(0, -1) + (full.endsWith('0') ? '1' : '0'));
  o.brokenMsg = await hb.locator('p.lmsg').innerText();
  o.brokenNow = await hb.locator('ul.now li').count();
  // f) the other pages are plain links
  o.otherLinks = await h0.locator('.panel', { hasText: 'ほかの ページ' }).locator('a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  // g) rest
  await h0.locator('button', { hasText: 'やすむ' }).click();
  o.door = await h0.locator('.rest svg.door').count();
  await h0.locator('button', { hasText: 'もどる' }).click();
  o.styleAttrs = await h0.evaluate(() => document.querySelectorAll('[style]').length);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
