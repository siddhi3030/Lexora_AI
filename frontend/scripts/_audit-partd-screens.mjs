/**
 * Part D UI audit: captures every real screen at desktop (1280x900) and
 * mobile (375x812) widths, INCLUDING everything Parts A-C added (consent
 * banner, multi-doc summary, comparison view, conversation thread) — not
 * just the original mockup-era screens.
 */
import puppeteer from 'puppeteer-core';

const BRAVE = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';
const SCRATCH =
  '/private/tmp/claude-501/-Users-siddhi-Desktop-LexoraAI/db4b9c4b-df96-415b-8cd7-fac7ded2feff/scratchpad';
const EMAIL = `partd-audit-${Date.now()}@example.com`;
const PASSWORD = 'full verification pass 2026';

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 200000,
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
  await new Promise((r) => setTimeout(r, 150));
  await page.screenshot({ path: `/tmp/lexora-d-${name}-desktop.png`, fullPage: true });
  await page.setViewport({ width: 375, height: 812 });
  await new Promise((r) => setTimeout(r, 150));
  await page.screenshot({ path: `/tmp/lexora-d-${name}-mobile.png`, fullPage: true });
  await page.setViewport({ width: 1280, height: 900 });
  console.log(`shot: ${name}`);
}

const context = await browser.createBrowserContext();
const page = await context.newPage();
page.on('pageerror', (e) => console.log('  pageerror:', e.message));

// 1. Logged-out gate
await page.goto(BASE, { waitUntil: 'networkidle0' });
await shot(page, '01-logged-out-gate');

// Register
await page.waitForSelector('[role="dialog"][aria-labelledby="auth-title"]');
await clickButtonByText(page, "Don't have an account? Create one");
await page.type('#auth-email', EMAIL);
await page.type('#auth-password', PASSWORD);
await clickButtonByText(page, 'Create account');
await page.waitForSelector('#query', { timeout: 15000 });

// 2. Home (logged in), coverage collapsed
await shot(page, '02-home-logged-in');

// 3. Coverage expanded
await clickButtonByText(page, 'What Lexora covers');
await page.waitForSelector('#coverage-panel');
await shot(page, '03-coverage-expanded');
await clickButtonByText(page, 'What Lexora covers');

// 4. My documents — consent banner (Part A, fresh account = needs consent)
await clickButtonByText(page, 'My documents');
await page.waitForSelector('[role="dialog"][aria-labelledby="documents-title"]');
await new Promise((r) => setTimeout(r, 500));
await shot(page, '04-documents-consent-banner');

// Upload two docs, confirm consent along the way
const fileInput = await page.$('input[type="file"]');
await fileInput.uploadFile(`${SCRATCH}/lease-v1.txt`);
const consentCheckbox = await page.$('[class*="consentBanner"] input[type="checkbox"]');
if (consentCheckbox) await consentCheckbox.click();
await page.evaluate(() => {
  const dialog = document.querySelector('[role="dialog"]');
  [...dialog.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Upload').click();
});
await page.waitForFunction(
  () => document.querySelector('ul')?.textContent.includes('lease-v1.txt'),
  {
    timeout: 120000,
  },
);

const fileInput2 = await page.$('input[type="file"]');
await fileInput2.uploadFile(`${SCRATCH}/lease-v2.txt`);
await page.evaluate(() => {
  const dialog = document.querySelector('[role="dialog"]');
  [...dialog.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Upload').click();
});
await page.waitForFunction(
  () => document.querySelector('ul')?.textContent.includes('lease-v2.txt'),
  {
    timeout: 120000,
  },
);

// 5. Documents list (post-consent, 2 docs) with selection controls
await shot(page, '05-documents-list-with-selection');

// 6. Single-document summary (Feature #3)
await page.evaluate(() => {
  const dialog = document.querySelector('[role="dialog"]');
  [...dialog.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Summarize').click();
});
await page.waitForSelector('[role="dialog"][aria-labelledby="summary-title"]', { timeout: 120000 });
await shot(page, '06-single-summary');
await page.evaluate(() => {
  const dialog = document.querySelector('[role="dialog"][aria-labelledby="summary-title"]');
  [...dialog.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Close').click();
});
await new Promise((r) => setTimeout(r, 300));

// 7. Multi-document summary (Feature #7) — select both
await page.evaluate(() => {
  document.querySelectorAll('ul li input[type="checkbox"]').forEach((cb) => cb.click());
});
await clickButtonByText(page, 'Summarize selected (2)');
await page.waitForSelector('[role="dialog"][aria-labelledby="multi-summary-title"]', {
  timeout: 150000,
});
await shot(page, '07-multi-summary');
await page.evaluate(() => {
  const dialog = document.querySelector('[role="dialog"][aria-labelledby="multi-summary-title"]');
  [...dialog.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Close').click();
});
await page.waitForFunction(
  () => !document.querySelector('[role="dialog"][aria-labelledby="multi-summary-title"]'),
  { timeout: 10000 },
);
await new Promise((r) => setTimeout(r, 300));

// 8. Comparison (Feature #6) — both still selected
await clickButtonByText(page, 'Compare selected');
await page.waitForSelector('[role="dialog"][aria-labelledby="comparison-title"]', {
  timeout: 150000,
});
await shot(page, '08-comparison');
await page.evaluate(() => {
  const dialog = document.querySelector('[role="dialog"][aria-labelledby="comparison-title"]');
  [...dialog.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Close').click();
});
await clickButtonByText(page, 'Close'); // closes DocumentsModal

// 9. Real answer + follow-up thread (Feature #4)
await page.type('#query', 'What is a contract of indemnity, I am in Mumbai?');
await clickButtonByText(page, 'Ask Lexora');
const consentDialog = await page.$('[role="dialog"][aria-labelledby="consent-title"]');
if (consentDialog) {
  await page.evaluate(() => document.querySelector('[role="dialog"] button').click());
}
await page.waitForSelector('section[aria-label="Answer"]', { timeout: 120000 });
await shot(page, '09-answer-with-followup-box');

await page.type('#followup-query', 'What if the promisor refuses, I am in Mumbai?');
await clickButtonByText(page, 'Ask follow-up');
await page.waitForFunction(
  () =>
    document.querySelectorAll(
      '[class*="turn"] section[aria-label="Answer"], [class*="turn"] [role="alert"]',
    ).length > 0,
  { timeout: 120000 },
);
await shot(page, '10-followup-thread');

// Escalation screen
await page.evaluate(() => {
  document.querySelector('#query').value = '';
});
await page.type('#query', 'I was arrested and given a summons by the police in Delhi');
await clickButtonByText(page, 'Ask Lexora');
await page.waitForSelector('section[aria-label="Referral to legal help"]', { timeout: 120000 });
await new Promise((r) => setTimeout(r, 500));
await shot(page, '11-escalation');

await browser.close();
console.log('DONE');
