import puppeteer from 'puppeteer-core';

const BRAVE =
  process.env.LEXORA_BROWSER ?? '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';
import os from 'node:os';
import path from 'node:path';
import { mkdirSync } from 'node:fs';
const OUT = process.env.LEXORA_SHOT_DIR ?? path.join(os.tmpdir(), 'lexora-ui-verify');
mkdirSync(OUT, { recursive: true });
const q = (s) => `${BASE}/?q=${encodeURIComponent(s)}`;

const consoleErrors = [];
const log = (...a) => console.log('•', ...a);

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 60000,
  args: [
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-extensions',
    '--disable-component-update',
    '--disable-background-networking',
  ],
});
let page = await browser.newPage();
async function freshPageIfClosed() {
  if (page.isClosed()) {
    page = await browser.newPage();
    page.on('pageerror', (e) => consoleErrors.push(`pageerror: ${e.message}`));
    log('recovered with a fresh page');
  }
}
page.on('pageerror', (e) => consoleErrors.push(`pageerror: ${e.message}`));
page.on('console', (m) => {
  if (m.type() === 'error') consoleErrors.push(`console.error: ${m.text()}`);
});

async function shot(name, viewport = { width: 1100, height: 900 }) {
  await freshPageIfClosed();
  await page.setViewport(viewport);
  await new Promise((r) => setTimeout(r, 150));
  await page.screenshot({ path: `${OUT}/p3-${name}.png`, fullPage: true });
  log('shot', name);
}

// ---- 1. Empty state ----
await page.setViewport({ width: 1100, height: 900 });
await page.goto(BASE, { waitUntil: 'networkidle0' });
await shot('empty');

// ---- 2. State-capture flow: ambiguous query → picker → answer ----
await page.goto(q('My landlord won’t return my security deposit'), { waitUntil: 'networkidle0' });
await page.waitForSelector('#state-picker');
await shot('picker');
await page.select('#state-picker', 'Karnataka');
await page.evaluate(() => {
  const form = document.querySelector('#state-picker').closest('form');
  form.querySelector('button[type="submit"]').click();
});
await page.waitForSelector('section[aria-label="Answer"]');
const pickedState = await page.$eval('section[aria-label="Answer"]', (el) =>
  el.textContent.includes('Karnataka'),
);
log('picker → answer shows picked state (Karnataka):', pickedState);
await shot('picker-answer');

// ---- 3. Loading state (auto-submit + 900ms window) ----
await page.goto(q('landlord deposit in Mumbai'), { waitUntil: 'domcontentloaded' });
try {
  await page.waitForSelector('[role="status"]', { timeout: 800 });
  await page.screenshot({ path: `${OUT}/p3-loading.png` });
  const loadingText = await page.$eval('[role="status"]', (el) => el.textContent);
  log('loading text:', JSON.stringify(loadingText));
} catch {
  log('loading state too fast to capture');
}
await page.waitForSelector('section[aria-label="Answer"]');
await shot('deposit');

// ---- 4. Source expansion (click) ----
const toggles = await page.$$('button[aria-expanded]');
log('source toggles found:', toggles.length);
await toggles[0].click();
await page.waitForSelector('a[href^="internal://"]');
const viewSource = await page.$eval('a[href^="internal://"]', (el) => el.textContent.trim());
log('view-source link text:', JSON.stringify(viewSource));
await shot('source-expanded');

// ---- 5. Draft-letter modal ----
for (const b of await page.$$('button')) {
  const t = await b.evaluate((el) => el.textContent);
  if (/letter/i.test(t)) {
    await b.click();
    break;
  }
}
await page.waitForSelector('[role="dialog"]');
const focusInModal = await page.evaluate(() => document.activeElement.textContent);
log('focus on modal open:', JSON.stringify(focusInModal));
const downloadDisabled = await page.$eval(
  '[role="dialog"] button[disabled]',
  (el) => el.textContent,
);
log('disabled button in modal:', JSON.stringify(downloadDisabled));
await shot('letter-modal');
await page.keyboard.press('Escape');
await new Promise((r) => setTimeout(r, 200));
log('Escape closes modal:', (await page.$('[role="dialog"]')) === null);

// ---- 6. Refund (incl. secondary-source labeling) ----
await page.goto(q('refund for defective phone'), { waitUntil: 'networkidle0' });
await page.waitForSelector('section[aria-label="Answer"]');
const secondaryTag = await page.evaluate(() =>
  [...document.querySelectorAll('article span')].some((el) =>
    el.textContent.includes('Secondary — not official text'),
  ),
);
log('refund: secondary_commentary source visibly labeled:', secondaryTag);
await shot('refund');

// ---- 7. Escalation screen (real EscalationAnswer) ----
await page.goto(q('I received a criminal summons'), { waitUntil: 'networkidle0' });
await page.waitForSelector('section[aria-label="Referral to legal help"]');
const esc = await page.evaluate(() => {
  const el = document.querySelector('section[aria-label="Referral to legal help"]');
  const text = el.textContent;
  return {
    resources: el.querySelectorAll('article').length,
    saysNotLegalAdvice: text.includes('not legal advice'),
    framesAsYourAdvice: /your legal advice/i.test(text),
    mentionsDlsa: text.includes('District Legal Services Authority'),
    freeAidBeforeCounsel: text.indexOf('Free legal aid') < text.indexOf('Licensed advocate'),
    badgeText: el.querySelector('span[title], .strip span, span')?.textContent?.trim(),
  };
});
log('escalation checks:', JSON.stringify(esc));
await shot('escalation');

// ---- 8. Error state ----
await page.goto(q('please fail now'), { waitUntil: 'networkidle0' });
await page.waitForSelector('[role="alert"]');
await shot('error');
log(
  'error retry button:',
  JSON.stringify(await page.$eval('[role="alert"] button', (el) => el.textContent)),
);

// ---- 9. Keyboard-only pass ----
await page.goto(q('landlord deposit in Mumbai'), { waitUntil: 'networkidle0' });
await page.waitForSelector('section[aria-label="Answer"]');
const order = [];
for (let i = 0; i < 14; i++) {
  await page.keyboard.press('Tab');
  const info = await page.evaluate(() => {
    const el = document.activeElement;
    const cs = getComputedStyle(el);
    return {
      tag: el.tagName.toLowerCase(),
      text: (el.textContent || el.getAttribute('aria-label') || el.id || '').trim().slice(0, 44),
      focusVisibleOutline: el.matches(':focus-visible')
        ? `${cs.outlineWidth} ${cs.outlineColor}`
        : 'n/a',
    };
  });
  order.push(info);
  if (info.text.includes('Legal Services Authority')) break;
}
console.log('TAB ORDER:');
for (const o of order) console.log('   ', o.tag, '|', o.text, '|', o.focusVisibleOutline);

await page.evaluate(() => document.querySelector('button[aria-expanded]').focus());
await page.keyboard.press('Enter');
await page.waitForSelector('a[href^="internal://"]');
log('keyboard Enter expands source card: true');

// ---- 10. Mobile 375px ----
const mobile = { width: 375, height: 800 };
await page.setViewport(mobile);
await page.goto(BASE, { waitUntil: 'networkidle0' });
await shot('m-empty', mobile);
await page.goto(q('landlord deposit in Mumbai'), { waitUntil: 'networkidle0' });
await page.waitForSelector('section[aria-label="Answer"]');
const overflow = await page.evaluate(() => ({
  scrollWidth: document.scrollingElement.scrollWidth,
  clientWidth: document.scrollingElement.clientWidth,
}));
log('375px horizontal overflow check:', JSON.stringify(overflow));
await shot('m-deposit', mobile);
await page.goto(q('I received a criminal summons'), { waitUntil: 'networkidle0' });
await page.waitForSelector('section[aria-label="Referral to legal help"]');
await shot('m-escalation', mobile);

console.log('CONSOLE ERRORS:', consoleErrors.length ? consoleErrors : 'none');
await browser.close();
