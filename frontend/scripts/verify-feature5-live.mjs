/**
 * Feature #5 real end-to-end verification: two real accounts, a real
 * uploaded document, a real generation pipeline run, driven through the
 * real UI (not curl, not unit tests). Requires `npm run dev` (frontend)
 * and `docker compose up` (backend, real Postgres, real Gemini/Groq)
 * already running. Companion to verify-live.mjs (Phase 9, logged-out
 * flows) — this script only exercises the account/personal-document path.
 *
 * User A and User B each get their own incognito-style browser context
 * (separate cookie jars) so this matches how two real, unrelated users
 * would actually hit the app — no cookie ever crosses contexts.
 */
import puppeteer from 'puppeteer-core';

const BRAVE =
  process.env.LEXORA_BROWSER ?? '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';
const DOC_PATH =
  '/private/tmp/claude-501/-Users-siddhi-Desktop-LexoraAI/db4b9c4b-df96-415b-8cd7-fac7ded2feff/scratchpad/personal-note.txt';
const B_DOC_PATH =
  '/private/tmp/claude-501/-Users-siddhi-Desktop-LexoraAI/db4b9c4b-df96-415b-8cd7-fac7ded2feff/scratchpad/b-grocery-list.txt';
const UNIQUE_REF = 'LX-RENT-4471';
const UNIQUE_NAME = 'Anand Raghavan';
const A_DOC_FILENAME = 'personal-note.txt';
const QUERY =
  "My landlord in Chennai won't return my ₹60,000 security deposit — what does my rental agreement say about the return timeline?";

const stamp = Date.now();
const EMAIL_A = `feature5-a-${stamp}@example.com`;
const EMAIL_B = `feature5-b-${stamp}@example.com`;
const PASSWORD = 'correct horse battery staple 1';

const results = [];
const record = (name, pass, note = '') => {
  results.push({ name, pass });
  console.log(`${pass ? 'PASS' : 'FAIL'} | ${name}${note ? ' — ' + note : ''}`);
};

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 180000,
  args: ['--no-first-run', '--no-default-browser-check', '--disable-extensions'],
});

async function newUserPage() {
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  page.on('pageerror', (e) => console.log('  pageerror:', e.message));
  return { context, page };
}

/** Clicks the first <button> whose trimmed text matches exactly — avoids
 * relying on Puppeteer's ::-p-text() pseudo-selector syntax, which varies
 * across versions; this is a plain DOM search instead. */
async function clickButtonByText(page, text) {
  const clicked = await page.evaluate((t) => {
    const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === t);
    if (!btn) return false;
    btn.click();
    return true;
  }, text);
  if (!clicked) throw new Error(`No <button> found with text "${text}"`);
}

async function hasButtonWithText(page, text) {
  return page.evaluate(
    (t) => [...document.querySelectorAll('button')].some((b) => b.textContent.trim() === t),
    text,
  );
}

async function register(page, email, password) {
  await page.goto(BASE, { waitUntil: 'networkidle0' });
  await clickButtonByText(page, 'Sign in');
  await page.waitForSelector('[role="dialog"][aria-labelledby="auth-title"]');
  await clickButtonByText(page, "Don't have an account? Create one");
  await page.type('#auth-email', email);
  await page.type('#auth-password', password);
  await clickButtonByText(page, 'Create account');
  await page.waitForSelector('[role="dialog"][aria-labelledby="auth-title"]', { hidden: true });
}

async function ackSessionConsent(page) {
  const consentDialog = await page.$('[role="dialog"][aria-labelledby="consent-title"]');
  if (consentDialog) {
    await page.evaluate(() => document.querySelector('[role="dialog"] button').click());
  }
}

// ---- User A: register, upload a personal document ----
const { context: ctxA, page: pageA } = await newUserPage();
await register(pageA, EMAIL_A, PASSWORD);
record('user A registers and is immediately logged in', await hasButtonWithText(pageA, 'Sign out'));

await clickButtonByText(pageA, 'My documents');
await pageA.waitForSelector('[role="dialog"][aria-labelledby="documents-title"]');
const fileInput = await pageA.$('input[type="file"]');
await fileInput.uploadFile(DOC_PATH);
const consentCheckbox = await pageA.$('input[type="checkbox"]');
if (consentCheckbox) await consentCheckbox.click();
await clickButtonByText(pageA, 'Upload');
await pageA.waitForFunction(
  () => document.querySelector('ul')?.textContent.includes('personal-note.txt'),
  { timeout: 20000 },
);
record("document uploads and appears in A's document list", true);

const docId = await pageA.evaluate(async () => {
  const r = await fetch('http://localhost:8000/api/documents', { credentials: 'include' });
  const docs = await r.json();
  return docs[0]?.document_id ?? null;
});
record('document_id resolvable for A via her own session', !!docId, `docId=${docId}`);

await clickButtonByText(pageA, 'Close');

// ---- User A: query with "include my documents" toggle on ----
await pageA.type('#query', QUERY);
const toggleA = await pageA.$('input[type="checkbox"]');
await toggleA.click();
await clickButtonByText(pageA, 'Ask Lexora');
await ackSessionConsent(pageA);

await Promise.race([
  pageA.waitForSelector('section[aria-label="Answer"]', { timeout: 100000 }),
  pageA.waitForSelector('[role="alert"][data-variant="abstained"]', { timeout: 100000 }),
]);

const aOutcome = await pageA.evaluate(() => ({
  hasAnswer: !!document.querySelector('section[aria-label="Answer"]'),
  hasAbstain: !!document.querySelector('[role="alert"][data-variant="abstained"]'),
  text: document.body.textContent,
}));

record(
  "A's query (toggle on) produces a real answer grounded in her own document",
  aOutcome.hasAnswer && aOutcome.text.includes(A_DOC_FILENAME),
  aOutcome.hasAnswer ? 'answer rendered, checking for cited filename' : 'no answer rendered',
);
if (aOutcome.hasAnswer) {
  await pageA.click('button[aria-expanded]');
  await new Promise((r) => setTimeout(r, 200));
  const detail = await pageA.evaluate(() => document.body.textContent);
  record(
    'user_document source card shows "Your document — not verified law" (not a seal)',
    detail.includes('Your document') && detail.includes('not verified law'),
  );
  await pageA.screenshot({ path: '/tmp/lexora-feature5-a-answer.png', fullPage: true });
}

// ---- User B: register (no documents), same query, toggle on ----
const { context: ctxB, page: pageB } = await newUserPage();
await register(pageB, EMAIL_B, PASSWORD);
record('user B registers and is immediately logged in', await hasButtonWithText(pageB, 'Sign out'));

const bDocsEmpty = await pageB.evaluate(async () => {
  const r = await fetch('http://localhost:8000/api/documents', { credentials: 'include' });
  const docs = await r.json();
  return docs.length === 0;
});
record('user B sees zero documents in her own account (has none)', bDocsEmpty);

// Direct isolation check: B tries to fetch A's document by ID.
const bFetchOfADoc = await pageB.evaluate(async (id) => {
  const r = await fetch(`http://localhost:8000/api/documents/${id}`, { credentials: 'include' });
  return r.status;
}, docId);
record(
  "B fetching A's document_id directly returns 404 (not 403, not the file)",
  bFetchOfADoc === 404,
  `status=${bFetchOfADoc}`,
);

// B needs her own upload-time document consent (accounts.consent) before
// personal-document search will run for her at all — uploads an unrelated
// document of her own (not A's) purely to grant that consent, matching a
// real user who has used the feature for something else entirely.
await clickButtonByText(pageB, 'My documents');
await pageB.waitForSelector('[role="dialog"][aria-labelledby="documents-title"]');
const fileInputB = await pageB.$('input[type="file"]');
await fileInputB.uploadFile(B_DOC_PATH);
const consentCheckboxB = await pageB.$('input[type="checkbox"]');
if (consentCheckboxB) await consentCheckboxB.click();
await clickButtonByText(pageB, 'Upload');
await pageB.waitForFunction(
  () => document.querySelector('ul')?.textContent.includes('b-grocery-list.txt'),
  { timeout: 20000 },
);
await clickButtonByText(pageB, 'Close');

await pageB.type('#query', QUERY);
const toggleB = await pageB.$('input[type="checkbox"]');
await toggleB.click();
await clickButtonByText(pageB, 'Ask Lexora');
await ackSessionConsent(pageB);

await Promise.race([
  pageB.waitForSelector('section[aria-label="Answer"]', { timeout: 100000 }),
  pageB.waitForSelector('[role="alert"][data-variant="abstained"]', { timeout: 100000 }),
]);

const bOutcome = await pageB.evaluate(() => ({
  hasAnswer: !!document.querySelector('section[aria-label="Answer"]'),
  hasAbstain: !!document.querySelector('[role="alert"][data-variant="abstained"]'),
  text: document.body.textContent,
}));

record(
  "B's identical query never leaks A's unique reference ID",
  !bOutcome.text.includes(UNIQUE_REF),
);
record("B's identical query never leaks A's landlord name", !bOutcome.text.includes(UNIQUE_NAME));
record(
  'B gets no personal-document-backed answer (abstained, since B has no docs and no public Act covers landlord deposits)',
  bOutcome.hasAbstain && !bOutcome.hasAnswer,
  `hasAnswer=${bOutcome.hasAnswer} hasAbstain=${bOutcome.hasAbstain}`,
);
await pageB.screenshot({ path: '/tmp/lexora-feature5-b-noleak.png', fullPage: true });

// ---- Cleanup: delete A's uploaded document via the real UI ----
await pageA.goto(BASE, { waitUntil: 'networkidle0' });
await clickButtonByText(pageA, 'My documents');
await pageA.waitForSelector('[role="dialog"][aria-labelledby="documents-title"]');
await pageA.waitForFunction(
  (name) => document.querySelector('ul')?.textContent.includes(name),
  { timeout: 10000 },
  A_DOC_FILENAME,
);
await clickButtonByText(pageA, 'Delete');
await pageA.waitForFunction(
  () => document.body.textContent.includes('No documents uploaded yet.'),
  {
    timeout: 10000,
  },
);
record("cleanup: A's test document deleted via the real UI", true);

await pageB.goto(BASE, { waitUntil: 'networkidle0' });
await clickButtonByText(pageB, 'My documents');
await pageB.waitForSelector('[role="dialog"][aria-labelledby="documents-title"]');
await pageB.waitForFunction(
  (name) => document.querySelector('ul')?.textContent.includes(name),
  { timeout: 10000 },
  'b-grocery-list.txt',
);
await clickButtonByText(pageB, 'Delete');
await pageB.waitForFunction(
  () => document.body.textContent.includes('No documents uploaded yet.'),
  {
    timeout: 10000,
  },
);
record("cleanup: B's test document deleted via the real UI", true);

await ctxA.close();
await ctxB.close();

console.log('\n=== SUMMARY ===');
for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'} | ${r.name}`);
const failed = results.filter((r) => !r.pass);
console.log(`\n${results.length - failed.length}/${results.length} passed`);

await browser.close();
process.exit(failed.length > 0 ? 1 : 0);
