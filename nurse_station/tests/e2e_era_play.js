// End-to-end script run by tests/test_era_play.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64');   // a 1x1 test image made for this test
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 430, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!u.startsWith('file:') && !u.startsWith('data:') && !u.startsWith('blob:')) reqs.push(u); });
  await pg.goto('file://' + process.argv[2]);
  const o = { bannersAt: [], speakers: [], scenes: [], bgLens: [] };
  const bgLen = () => pg.evaluate(() => document.getElementById('bg').style.backgroundImage.length);
  const counter = async () => (await pg.locator('div.small, p.small').filter({ hasText: /^\d+ \/ \d+$/ }).first().innerText());
  const next = pg.locator('button', { hasText: /^つぎへ$/ });
  for (let i = 0; i < 22; i++) {
    const n = await counter();
    o.speakers.push(await pg.locator('p.who').innerText());
    if (await pg.locator('h1', { hasText: /夜明け|湖|レース/ }).count()) o.scenes.push(await pg.locator('#stage h1').innerText());
    if (await pg.locator('#stage h2').count()) o.bannersAt.push(n);
    if (i === 0 || i === 7 || i === 15) o.bgLens.push(await bgLen());
    if (i < 21) await next.click();
  }
  o.lastButton = await pg.locator('button', { hasText: /はじめから/ }).count();
  await pg.locator('button', { hasText: /はじめから/ }).click();
  o.restart = await counter();
  // manga ballot: go to beat 6
  for (let i = 0; i < 5; i++) await next.click();
  const go = pg.locator('button', { hasText: 'バナーに 書く' });
  const msg = async () => (await pg.locator('#stage p[aria-live]').last().innerText());
  await go.click(); o.mangaEmpty = await msg();
  await pg.locator('input[type=text]').nth(0).fill('あ'.repeat(31)); await go.click(); o.mangaLong = await msg();
  o.keptAfterLong = await pg.locator('input[type=text]').nth(0).inputValue();
  await pg.locator('input[type=text]').nth(0).fill('Same'); await pg.locator('input[type=text]').nth(1).fill('same'); await go.click(); o.mangaDup = await msg();
  o.keptAfterDup = [await pg.locator('input[type=text]').nth(0).inputValue(), await pg.locator('input[type=text]').nth(1).inputValue()];
  await pg.locator('input[type=text]').nth(0).fill('テスト作品A'); await pg.locator('input[type=text]').nth(1).fill('テスト作品B'); await go.click(); o.mangaOk = await msg();
  o.mangaBanner = await pg.locator('#stage svg').textContent();
  await pg.locator('button', { hasText: '消す' }).click();
  o.bannerGone = await pg.locator('#stage svg').count();
  // a banner disappears when the reader moves on; the ballot is empty again on return
  await next.click(); o.bannerOffCue = await pg.locator('#stage h2').count();
  await pg.locator('button', { hasText: 'もどる' }).click();
  o.inputsEmpty = (await pg.locator('input[type=text]').nth(0).inputValue()) === '' && (await pg.locator('input[type=text]').nth(1).inputValue()) === '';
  // music ballot: beat 13
  for (let i = 0; i < 7; i++) await next.click();
  o.at13 = await counter();
  await go.click(); o.musicDecade = await msg();
  await pg.locator('select[aria-label="年代"]').selectOption('1990年代'); await go.click(); o.musicEmpty = await msg();
  o.keptDecade = await pg.locator('select[aria-label="年代"]').inputValue();
  await pg.locator('select').nth(1).selectOption('ロック'); await pg.locator('select').nth(2).selectOption('ロック'); await go.click(); o.musicDup = await msg();
  o.keptGenres = [await pg.locator('select').nth(1).inputValue(), await pg.locator('select').nth(2).inputValue()];
  await pg.locator('select').nth(2).selectOption('ジャズ'); await pg.locator('select').nth(3).selectOption('クラシック'); await go.click(); o.musicOk = await msg();
  o.musicBanner = await pg.locator('#stage svg').textContent();
  // rest
  await pg.locator('button', { hasText: '休む' }).click();
  o.rest = await pg.locator('.rest').innerText();
  await pg.locator('button', { hasText: '戻る' }).click();
  // the photo slot
  await pg.locator('#pick').setInputFiles({ name: 'test.png', mimeType: 'image/png', buffer: PNG });
  o.bg = await pg.evaluate(() => document.getElementById('bg').style.backgroundImage);
  await pg.locator('#clear').click();
  o.bgAfter = await pg.evaluate(() => document.getElementById('bg').style.backgroundImage);
  o.bgAfterLen = await bgLen();
  await pg.locator('#pick').setInputFiles({ name: 'note.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') });
  o.notImage = await pg.locator('#pmsg').innerText();
  o.bgStillLen = await bgLen();
  o.scene = await pg.evaluate(() => document.getElementById('stage').getAttribute('data-scene'));
  o.errs = errs; o.externalRequests = reqs;
  console.log(JSON.stringify(o));
  await b.close();
})();
