// Render the two review compositions and check the controls without running an agent.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '..');
const out = path.join(root, '.impeccable/mocks/decision');
const review = path.join(root, '.impeccable/review/brief');
fs.mkdirSync(out, { recursive: true });
fs.mkdirSync(review, { recursive: true });
const font = fs.readFileSync(path.join(root, 'site/assets/fonts/dm-sans-latin.woff2')).toString('base64');
const html = fs.readFileSync(path.join(__dirname, 'visual-brief.html'), 'utf8').replace('../site/assets/fonts/dm-sans-latin.woff2', `data:font/woff2;base64,${font}`);
const variants = ['demo-first', 'folders-first'];
for (const name of variants) fs.writeFileSync(path.join(out, `${name}.html`), name === 'demo-first' ? html : html.replace('<header>', '<body class="dark-first"><header>'));
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    for (const name of variants) {
      for (const width of [390, 1440]) {
        await page.setViewportSize({ width, height: 1000 });
        await page.goto(pathToFileURL(path.join(out, `${name}.html`)).href);
        await page.evaluate(() => document.fonts.ready);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${name} overflows at ${width}`);
        await page.getByRole('button', { name: 'Morning', exact: true }).click();
        assert.equal(await page.locator('#view-title').textContent(), 'Good morning.');
        await page.getByRole('button', { name: 'Running', exact: true }).click();
        assert.equal(await page.locator('#view-count').textContent(), 'Example · task 1 of 3');
        await page.getByRole('button', { name: 'Tonight', exact: true }).click();
        await page.locator('[data-step="2"]').click();
        assert.equal(await page.locator('#sheet-state').textContent(), 'No automatic merge');
        await page.locator('[data-step="0"]').click();
        await page.locator('#motion').click();
        assert(await page.locator('body').evaluate(el => el.classList.contains('paused')));
        await page.evaluate(() => scrollTo(0, 0));
        await page.screenshot({ path: path.join(review, `${name}-${width}.png`), fullPage: true });
      }
    }
    await page.emulateMedia({ reducedMotion: 'reduce' });
    assert.equal(await page.locator('.ambient').evaluate(el => getComputedStyle(el).animationName), 'none');
    assert.deepEqual(errors, []);
    const board = process.env.BRIEF_BOARD_URL;
    if (board) {
      await page.setViewportSize({ width: 1440, height: 1000 });
      await page.goto(board);
      await page.waitForFunction(() => document.body.innerText.includes('The working preview'));
      await page.screenshot({ path: path.join(review, 'decision-board.png'), fullPage: true });
    }
    console.log('PASS: 2 compositions × 2 viewport sizes; view/folder controls, motion pause, reduced motion, overflow and page errors.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
