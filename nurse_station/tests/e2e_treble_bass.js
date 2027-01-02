// End-to-end script run by tests/test_treble_bass.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 420, height: 900 }, deviceScaleFactor: 1 });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) reqs.push(r.url()); });
  await pg.goto('file://' + process.argv[2]);
  const o = {};
  o.title = await pg.locator('h1').innerText();
  o.fairyButtons = await pg.locator('button[aria-pressed]').count();
  o.q1 = await pg.locator('.card p', { hasText: '音の名前(アルファベット)は?' }).first().innerText();
  await pg.locator('button', { hasText: /^E$/ }).click();                  // treble line 1 is E4
  o.fb1 = await pg.locator('p[aria-live]').innerText();
  await pg.locator('button', { hasText: '次へ' }).click();
  await pg.locator('button', { hasText: /^C$/ }).click();                  // treble space 1 is F4 (wrong on purpose)
  o.fb2 = await pg.locator('p[aria-live]').innerText();
  await pg.locator('button', { hasText: '休む' }).click();
  o.rest = await pg.locator('.rest').innerText();
  await pg.locator('button', { hasText: '戻る' }).click();
  o.back = await pg.locator('div.small', { hasText: '問' }).innerText();
  let n = 0;
  for (let i = 0; i < 60; i++) {
    const show = pg.locator('button', { hasText: '答えを見る' });
    if (!(await show.count())) break;
    await show.click(); n++;
    await pg.locator('button', { hasText: '次へ' }).click();
  }
  o.shown = n;
  o.end = await pg.locator('.card p', { hasText: 'おしまい' }).innerText();
  o.errs = errs; o.externalRequests = reqs;
  o.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  console.log(JSON.stringify(o));
  await b.close();
})();
