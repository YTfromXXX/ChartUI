// End-to-end script for tests/test_first_games.py (needs node and playwright)
const { chromium } = require('playwright');
(async () => {
  const file = process.argv[2], shot = process.argv[3];
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 430, height: 900 } });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) reqs.push(u); });
  await pg.goto('file://' + file);
  const o = {};
  o.menu = await pg.locator('.panel h2').allInnerTexts();
  // duel: always play the first remaining card
  await pg.locator('button', { hasText: 'タロット・デュエル' }).first().click();
  o.handStart = await pg.locator('button.card').count();
  o.cpuBacks = await pg.locator('svg.cb').count();
  o.duelSteps = [];
  while (await pg.locator('button.card').count() > 0) {
    await pg.locator('button.card').first().click();
    o.duelSteps.push((await pg.locator('p', { hasText: /^あなた \d+ — あいて \d+$/ }).innerText()));
  }
  o.duelFinal = o.duelSteps[o.duelSteps.length - 1];
  o.duelMsg = await pg.locator('.msg').innerText();
  // sugoroku: 20 rolls, then undo 2
  await pg.locator('button', { hasText: 'METADOGG ソリティア双六' }).first().click();
  o.squares = await pg.locator('.sq').count();
  for (let i = 0; i < 20; i++) await pg.locator('button', { hasText: 'さいころを ふる' }).click();
  o.sg20 = await pg.locator('p', { hasText: /^手数/ }).innerText();
  o.here = await pg.locator('.sq.here').count();
  await pg.locator('button', { hasText: 'ひとつ もどす' }).click();
  await pg.locator('button', { hasText: 'ひとつ もどす' }).click();
  o.sg18 = await pg.locator('p', { hasText: /^手数/ }).innerText();
  // music: pick a tiny file; it must become a blob url and start nothing by itself
  await pg.locator('input[type=file]').setInputFiles({ name: 'my-song.wav', mimeType: 'audio/wav', buffer: Buffer.from('RIFF....WAVEfmt ') });
  o.audioSrc = (await pg.locator('audio').getAttribute('src')) || '';
  o.audioPaused = await pg.locator('audio').evaluate(a => a.paused);
  o.audioLabel = await pg.locator('p', { hasText: 'えらんだ 曲:' }).innerText();
  // rest and back
  await pg.locator('button', { hasText: '休む' }).click();
  o.door = await pg.locator('.rest svg.door').count();
  await pg.locator('button', { hasText: '戻る' }).click();
  o.doorAfter = await pg.locator('svg.door').count();
  o.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  if (shot) { await pg.locator('button', { hasText: 'タロット・デュエル' }).first().click(); await pg.screenshot({ path: shot, fullPage: true }); }
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
