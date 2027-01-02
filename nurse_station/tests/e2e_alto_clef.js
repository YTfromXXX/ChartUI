// End-to-end script run by tests/test_alto_clef.py (needs node and playwright; the test is skipped otherwise)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 420, height: 900 }, deviceScaleFactor: 1 });
  const errs = [], reqs = [];
  pg.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror ' + e.message));
  pg.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) reqs.push(r.url()); });
  await pg.goto('file://' + process.argv[2]);
  const out = {};
  out.title = await pg.locator('h1').innerText();
  out.steps = await pg.locator('h2').allInnerTexts();
  out.fairyButtons = await pg.locator('button[aria-pressed]').count();
  await pg.locator('button[aria-pressed]', { hasText: '藍' }).click();
  out.fairyLine = (await pg.locator('.card p').first().innerText());
  // question 1: position 0 (line 1) in alto -> F
  out.q1 = await pg.locator('.card p', { hasText: '音の名前(アルファベット)は?' }).first().innerText();
  await pg.locator('button', { hasText: /^F$/ }).click();
  out.fb1 = await pg.locator('p[aria-live]').innerText();
  await pg.locator('button', { hasText: '次へ' }).click();
  await pg.locator('button', { hasText: /^A$/ }).click();   // position 1 = G (wrong on purpose)
  out.fb2 = await pg.locator('p[aria-live]').innerText();
  await pg.locator('button', { hasText: '休む' }).click();
  out.rest = await pg.locator('.rest').innerText();
  await pg.locator('button', { hasText: '戻る' }).click();
  out.backToQ = await pg.locator('div.small', { hasText: '問' }).innerText();
  // walk through every question using "answer" button, count
  let n = 0;
  for (let i = 0; i < 40; i++) {
    const show = pg.locator('button', { hasText: '答えを見る' });
    if (!(await show.count())) break;
    await show.click(); n++;
    await pg.locator('button', { hasText: '次へ' }).click();
  }
  out.answeredByShow = n;
  out.end = await pg.locator('.card p', { hasText: 'おしまい' }).innerText();
  out.svgCount = await pg.locator('svg').count();
  out.errs = errs; out.externalRequests = reqs;
  out.styleAttrs = await pg.evaluate(() => document.querySelectorAll('[style]').length);
  out.timers = await pg.evaluate(() => typeof window.setInterval === 'function');
  console.log(JSON.stringify(out));
  await b.close();
})();
