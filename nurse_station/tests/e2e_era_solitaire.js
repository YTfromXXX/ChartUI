// End-to-end script run by tests/test_era_solitaire.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
const fs = require('fs');
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64');   // a 1x1 test image made for this test
(async () => {
  const data = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 430, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!u.startsWith('file:') && !u.startsWith('data:') && !u.startsWith('blob:')) reqs.push(u); });
  await pg.goto('file://' + process.argv[2]);
  const o = { wins: [], deals: data.deals.length };
  const bubble = async () => (await pg.locator('p[aria-live]').innerText());
  o.start = await bubble();
  // a wrong move: the first deal's piles, park one card, then try another non-next top while the spare place is full
  const d0 = data.deals[0];
  const tops = d0.piles.map(p => p[p.length - 1]);
  const non0 = tops.map((t, i) => [t, i]).filter(x => x[0] !== 0).map(x => x[1]);
  await pg.locator('.pile').nth(non0[0]).locator('button').click();
  o.park = await bubble();
  await pg.locator('.pile').nth(non0[1]).locator('button').click();
  o.full = await bubble();
  await pg.locator('button', { hasText: 'ひとつ もどす' }).click();
  o.undo = await bubble();
  await pg.locator('button', { hasText: 'ひとつ もどす' }).click();       // back to the start: nothing to undo, nothing breaks
  await pg.locator('button', { hasText: 'もういちど' }).click();
  for (let i = 0; i < data.deals.length; i++) {
    if (i > 0) await pg.locator('button', { hasText: 'べつの くばり' }).click();
    for (const c of data.deals[i].solution_clicks) {
      if (c === 'c') await pg.locator('.pile').nth(4).locator('button').click();
      else await pg.locator('.pile').nth(parseInt(c.slice(1))).locator('button').click();
    }
    o.wins.push(await bubble());
  }
  o.ladderDone = await pg.locator('.card.done').count();
  await pg.locator('button', { hasText: '休む' }).click();
  o.rest = await pg.locator('.rest').innerText();
  await pg.locator('button', { hasText: '戻る' }).click();
  // the photo slot
  await pg.locator('#pick').setInputFiles({ name: 'test.png', mimeType: 'image/png', buffer: PNG });
  o.bg = await pg.evaluate(() => document.getElementById('bg').style.backgroundImage);
  o.pmsg = await pg.locator('#pmsg').innerText();
  await pg.locator('#clear').click();
  o.bgAfter = await pg.evaluate(() => document.getElementById('bg').style.backgroundImage);
  await pg.locator('#pick').setInputFiles({ name: 'note.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') });
  o.notImage = await pg.locator('#pmsg').innerText();
  o.bgStill = await pg.evaluate(() => document.getElementById('bg').style.backgroundImage);
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
