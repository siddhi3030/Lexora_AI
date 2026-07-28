import puppeteer from 'puppeteer-core';

const BRAVE = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';
const SCRATCH =
  '/private/tmp/claude-501/-Users-siddhi-Desktop-LexoraAI/a321340c-dd33-444c-bb27-0774b49944cc/scratchpad';
const OUT = SCRATCH;

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 300000,
  args: ['--no-first-run', '--no-default-browser-check', '--disable-extensions'],
});

async function shot(page, name) {
  await page.setViewport({ width: 1200, height: 900 });
  await new Promise((r) => setTimeout(r, 200));
  await page.screenshot({ path: `${OUT}/scan-${name}.png`, fullPage: true });
  console.log(`shot: ${name}`);
}

const context = await browser.createBrowserContext();
const page = await context.newPage();
page.on('pageerror', (e) => console.log('  pageerror:', e.message));
page.on('console', (m) => {
  if (m.type() === 'error') console.log('  console error:', m.text());
});

try {
  // 1. Reach /scan with NO login at all — the whole point of this feature.
  await page.goto(`${BASE}/scan`, { waitUntil: 'networkidle0' });
  const hasAuthGate = await page.$('[role="dialog"][aria-labelledby="auth-title"]');
  if (hasAuthGate) throw new Error('FAIL: /scan is gated behind login — must be anonymous');
  await page.waitForSelector('#scan-heading');
  console.log('PASS: /scan reachable with no login');
  await shot(page, '01-page-no-login');

  // 2. Upload a file -> consent notice appears
  const fileInput = await page.$('input[type="file"]');
  await fileInput.uploadFile(`${SCRATCH}/wage_fine_notice.png`);
  await page.waitForSelector('button[type="submit"]:not([disabled])');
  await page.click('button[type="submit"]');
  await page.waitForSelector('[role="dialog"][aria-labelledby="scan-consent-title"]', {
    timeout: 10000,
  });
  await shot(page, '02-consent-notice');

  const clicked = await page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find(
      (b) => b.textContent.trim() === 'I understand — scan my document',
    );
    if (!btn) return false;
    btn.click();
    return true;
  });
  if (!clicked) throw new Error('FAIL: could not find consent acknowledge button');

  // 3. Real backend call in flight -> may hit needs_state or go straight to results
  const outcome = await Promise.race([
    page.waitForSelector('[aria-label="Scan result"]', { timeout: 200000 }).then(() => 'result'),
    page
      .waitForFunction(() => document.body.textContent.includes('Which state does this concern'), {
        timeout: 200000,
      })
      .then(() => 'needs_state'),
  ]);

  if (outcome === 'needs_state') {
    await shot(page, '03-state-picker');
    await page.select('select', 'Delhi');
    await page.evaluate(() => {
      const btn = [...document.querySelectorAll('button')].find(
        (b) => b.textContent.trim() === 'Continue',
      );
      btn.click();
    });
    await page.waitForSelector('[aria-label="Scan result"]', { timeout: 200000 });
  }

  await new Promise((r) => setTimeout(r, 300));
  await shot(page, '04-result');
  console.log('PASS: real scan result rendered');

  console.log('DONE');
} catch (err) {
  console.error('FAILED:', err);
  await page.screenshot({ path: `${OUT}/scan-FAILURE.png`, fullPage: true }).catch(() => {});
  process.exitCode = 1;
} finally {
  await browser.close();
}
