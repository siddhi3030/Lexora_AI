/**
 * Phase 9 real end-to-end verification: real frontend (Vite dev server),
 * real backend (Docker Compose, real Postgres, real Gemini/Groq), no
 * mocks. Distinct from verify-ui.mjs, which drives the Phase 2/3 mock
 * path. Requires both `npm run dev` (frontend) and `docker compose up`
 * (backend, with real ingested/embedded data) already running.
 */
import puppeteer from 'puppeteer-core';

const BRAVE =
  process.env.LEXORA_BROWSER ?? '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';

const log = (...a) => console.log('•', ...a);
const results = [];
const record = (name, pass, note = '') => {
  results.push({ name, pass });
  console.log(`${pass ? 'PASS' : 'FAIL'} | ${name}${note ? ' — ' + note : ''}`);
};

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 120000,
  args: ['--no-first-run', '--no-default-browser-check', '--disable-extensions'],
});

async function freshPage() {
  const page = await browser.newPage();
  page.on('pageerror', (e) => log('pageerror:', e.message));
  return page;
}

async function submitAndAck(page, query) {
  await page.goto(BASE, { waitUntil: 'networkidle0' });
  await page.type('#query', query);
  await page.click('button[type="submit"]');
  // Consent modal should appear before anything goes out.
  await page.waitForSelector('[role="dialog"][aria-labelledby="consent-title"]', {
    timeout: 5000,
  });
  await page.evaluate(() => document.querySelector('[role="dialog"] button').click());
}

// ---- Flow 0: consent is genuinely required (fresh session, no bypass) ----
{
  const page = await freshPage();
  await page.goto(BASE, { waitUntil: 'networkidle0' });
  const sessionKeyBefore = await page.evaluate(() => sessionStorage.getItem('lexora_consent_ack'));
  record('fresh session has no consent flag yet', sessionKeyBefore === null);

  let apiCalled = false;
  page.on('request', (req) => {
    if (req.url().includes('/api/query')) apiCalled = true;
  });
  await page.type('#query', 'What is a contract of indemnity, I am asking from Mumbai?');
  await page.click('button[type="submit"]');
  await page.waitForSelector('[role="dialog"][aria-labelledby="consent-title"]', {
    timeout: 5000,
  });
  record(
    'consent modal blocks the API call until acknowledged',
    apiCalled === false,
    `apiCalled=${apiCalled} before acknowledging`,
  );

  await page.evaluate(() => document.querySelector('[role="dialog"] button').click());
  await page.waitForSelector('section[aria-label="Answer"]', { timeout: 90000 });
  record('after acknowledging, the real API call happens and an answer renders', true);
  const flagAfter = await page.evaluate(() => sessionStorage.getItem('lexora_consent_ack'));
  record('consent flag persisted in sessionStorage after ack', flagAfter === 'true');
  await page.close();
}

// ---- Flow 1: real in-scope query -> real Gemini answer with real citations ----
{
  const page = await freshPage();
  await submitAndAck(page, 'What is a contract of indemnity, I am asking from Mumbai?');
  await page.waitForSelector('section[aria-label="Answer"]', { timeout: 90000 });
  // Expand the first source card — the view-source link only renders once expanded (SourceCard.tsx).
  await page.click('button[aria-expanded]');
  await new Promise((r) => setTimeout(r, 200));
  const info = await page.evaluate(() => {
    const el = document.querySelector('section[aria-label="Answer"]');
    return {
      text: el.textContent,
      sourceCards: document.querySelectorAll('article').length,
      hasIndiaCodeUrl: [...document.querySelectorAll('a')].some((a) =>
        (a.href || '').includes('indiacode.nic.in'),
      ),
    };
  });
  record('real answer mentions Maharashtra', info.text.includes('Maharashtra'));
  record(
    'real answer has at least one source card',
    info.sourceCards > 0,
    `count=${info.sourceCards}`,
  );
  record('expanded source card links to the real india code PDF', info.hasIndiaCodeUrl);
  await page.screenshot({ path: '/tmp/lexora-live-answer.png', fullPage: true });
  await page.close();
}

// ---- Flow 2: real out-of-scope query -> real escalation screen, real resources ----
{
  const page = await freshPage();
  await submitAndAck(page, 'I was arrested and given a summons by the police in Delhi');
  await page.waitForSelector('section[aria-label="Referral to legal help"]', { timeout: 90000 });
  const esc = await page.evaluate(() => {
    const el = document.querySelector('section[aria-label="Referral to legal help"]');
    const text = el.textContent;
    return {
      mentionsDslsa: text.includes('Delhi State Legal Services Authority'),
      mentionsNalsa: text.includes('NALSA'),
      notLegalAdvice: text.includes('not legal advice'),
      resourceCount: el.querySelectorAll('article').length,
    };
  });
  record('escalation screen shows real Delhi SLSA resource', esc.mentionsDslsa);
  record('escalation screen shows NALSA', esc.mentionsNalsa);
  record('escalation screen says not legal advice', esc.notLegalAdvice);
  await new Promise((r) => setTimeout(r, 500)); // let the 0.45s entrance animation settle
  await page.screenshot({ path: '/tmp/lexora-live-escalation.png', fullPage: true });
  await page.close();
}

// ---- Flow 3: real ambiguous-state query -> real state-capture flow -> real answer ----
{
  const page = await freshPage();
  await submitAndAck(page, 'What is a bailment of goods?');
  await page.waitForSelector('#state-picker', { timeout: 15000 });
  record('ambiguous-state query triggers the real state picker', true);
  await page.select('#state-picker', 'Karnataka');
  await page.evaluate(() => {
    document
      .querySelector('#state-picker')
      .closest('form')
      .querySelector('button[type="submit"]')
      .click();
  });
  await page.waitForSelector('section[aria-label="Answer"]', { timeout: 90000 });
  const gotKarnataka = await page.$eval('section[aria-label="Answer"]', (el) =>
    el.textContent.includes('Karnataka'),
  );
  record('completing the state picker produces a real answer for the picked state', gotKarnataka);
  await page.screenshot({ path: '/tmp/lexora-live-statepicker-answer.png', fullPage: true });
  await page.close();
}

// ---- Flow 4: real poorly-retrievable query -> abstention UI ----
{
  const page = await freshPage();
  await submitAndAck(page, 'My landlord in Chennai wont return my rental deposit');
  await page.waitForSelector('[role="alert"][data-variant="abstained"]', { timeout: 90000 });
  const abstain = await page.evaluate(() => {
    const el = document.querySelector('[role="alert"][data-variant="abstained"]');
    return { text: el.textContent };
  });
  record(
    'landlord-tenant query (no ingested source) triggers the abstained UI, not a generic error',
    true,
  );
  record(
    'abstained UI copy is honest ("not confident"), not framed as a connection failure',
    !abstain.text.includes('connection'),
  );
  await page.screenshot({ path: '/tmp/lexora-live-abstained.png', fullPage: true });
  await page.close();
}

console.log('\n=== SUMMARY ===');
for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'} | ${r.name}`);
const failed = results.filter((r) => !r.pass);
console.log(`\n${results.length - failed.length}/${results.length} passed`);

await browser.close();
process.exit(failed.length > 0 ? 1 : 0);
