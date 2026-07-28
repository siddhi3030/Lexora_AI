import puppeteer from 'puppeteer-core';

const BRAVE = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';
const OUT =
  '/private/tmp/claude-501/-Users-siddhi-Desktop-LexoraAI/a321340c-dd33-444c-bb27-0774b49944cc/scratchpad/screenshots';
const EMAIL = `readme-shots-${Date.now()}@example.com`;
const PASSWORD = 'readme screenshot pass 2026';

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 300000,
  args: ['--no-first-run', '--no-default-browser-check', '--disable-extensions'],
});

async function clickButtonByText(page, text) {
  const clicked = await page.evaluate((t) => {
    const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === t);
    if (!btn) return false;
    btn.click();
    return true;
  }, text);
  if (!clicked) throw new Error(`No <button> found with text "${text}"`);
}

async function shot(page, name) {
  await page.setViewport({ width: 1280, height: 900 });
  await new Promise((r) => setTimeout(r, 200));
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
  console.log(`shot: ${name}`);
}

const context = await browser.createBrowserContext();
const page = await context.newPage();
page.on('pageerror', (e) => console.log('  pageerror:', e.message));
page.on('console', (m) => {
  if (m.type() === 'error') console.log('  console error:', m.text());
});

try {
  // 1. Logged-out gate (mandatory auth modal)
  await page.goto(BASE, { waitUntil: 'networkidle0' });
  await page.waitForSelector('[role="dialog"][aria-labelledby="auth-title"]');
  await shot(page, '01-auth-gate');

  // Register a fresh throwaway account
  await clickButtonByText(page, "Don't have an account? Create one");
  await page.type('#auth-email', EMAIL);
  await page.type('#auth-password', PASSWORD);
  await clickButtonByText(page, 'Create account');
  await page.waitForSelector('#query', { timeout: 15000 });

  // 2. Home, logged in
  await shot(page, '02-home');

  // 3. Real in-scope query -> consent notice -> real generated answer
  await page.type('#query', 'What makes an agreement a valid, enforceable contract?');
  await page.evaluate(() => {
    document.querySelector('#query').closest('form').requestSubmit();
  });
  await page.waitForSelector('[role="dialog"][aria-labelledby="consent-title"]', {
    timeout: 15000,
  });
  await shot(page, '03-consent-notice');
  await clickButtonByText(page, 'I understand — send my question');

  // The backend's state heuristic may ask which state this concerns.
  const needsState = await Promise.race([
    page.waitForSelector('[aria-label="Answer"]', { timeout: 180000 }).then(() => false),
    page
      .waitForFunction(() => document.body.textContent.includes('Which state does this concern'), {
        timeout: 180000,
      })
      .then(() => true),
  ]);

  if (needsState) {
    await shot(page, '04-state-picker');
    await page.select('select', 'Delhi');
    await clickButtonByText(page, 'Continue');
    await page.waitForSelector('[aria-label="Answer"]', { timeout: 180000 });
  }

  await new Promise((r) => setTimeout(r, 500));
  await shot(page, '05-answer-with-citations');

  // 4. Out-of-scope query -> deterministic escalation (no further consent needed)
  await page.evaluate(() => {
    document.querySelector('#query').value = '';
  });
  await page.type('#query', 'My husband wants a divorce, what should I do?');
  await page.evaluate(() => {
    document.querySelector('#query').closest('form').requestSubmit();
  });
  await page.waitForSelector('[class*="escalation"]', { timeout: 30000 }).catch(() => {});
  await new Promise((r) => setTimeout(r, 500));
  await shot(page, '06-escalation');

  console.log('DONE');
} catch (err) {
  console.error('FAILED:', err);
  await page.screenshot({ path: `${OUT}/FAILURE.png`, fullPage: true }).catch(() => {});
  process.exitCode = 1;
} finally {
  await browser.close();
}
