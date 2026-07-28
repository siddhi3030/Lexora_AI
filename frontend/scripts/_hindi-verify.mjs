import puppeteer from 'puppeteer-core';

const BRAVE = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const BASE = 'http://localhost:5173';
const OUT =
  '/private/tmp/claude-501/-Users-siddhi-Desktop-LexoraAI/a321340c-dd33-444c-bb27-0774b49944cc/scratchpad';

const browser = await puppeteer.launch({
  executablePath: BRAVE,
  headless: true,
  protocolTimeout: 300000,
  args: ['--no-first-run', '--no-default-browser-check', '--disable-extensions'],
});

async function shot(page, name) {
  await page.setViewport({ width: 1200, height: 1100 });
  await new Promise((r) => setTimeout(r, 200));
  await page.screenshot({ path: `${OUT}/hindi-${name}.png`, fullPage: true });
  console.log(`shot: ${name}`);
}

function clickButtonByText(page, text) {
  return page.evaluate((t) => {
    const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === t);
    if (!btn) return false;
    btn.click();
    return true;
  }, text);
}

const context = await browser.createBrowserContext();
const page = await context.newPage();
page.on('pageerror', (e) => console.log('  pageerror:', e.message));
page.on('console', (m) => {
  if (m.type() === 'error') console.log('  console error:', m.text());
});

try {
  await page.goto(BASE, { waitUntil: 'networkidle0' });

  // Register a fresh account (this app requires login for the main Q&A flow).
  await page.waitForSelector('[role="dialog"][aria-labelledby="auth-title"]');
  await clickButtonByText(page, "Don't have an account? Create one");
  await page.type('#auth-email', `hindi-verify-${Date.now()}@example.com`);
  await page.type('#auth-password', 'hindi verification pass 2026');
  await clickButtonByText(page, 'Create account');
  await page.waitForSelector('#query', { timeout: 15000 });
  await shot(page, '01-logged-in-english');

  // Switch to Hindi via the header LanguageSwitcher.
  const switched = await page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find(
      (b) => b.textContent.trim() === 'हिंदी',
    );
    if (!btn) return false;
    btn.click();
    return true;
  });
  if (!switched) throw new Error('FAIL: could not find the Hindi language switcher button');
  await new Promise((r) => setTimeout(r, 300));
  await shot(page, '02-ui-switched-to-hindi');

  // Submit a real Hindi query: "My landlord is not returning my security deposit."
  const hindiQuery =
    'मेरा नियोक्ता देर से आने के लिए जुर्माने के रूप में मेरे वेतन से 2000 रुपये काट रहा है।';
  await page.type('#query', hindiQuery);
  await page.evaluate(() => {
    document.querySelector('#query').closest('form').requestSubmit();
  });

  // Consent notice (Hindi copy) should appear first.
  await page.waitForSelector('[role="dialog"][aria-labelledby="consent-title"]', {
    timeout: 15000,
  });
  await shot(page, '03-consent-notice-hindi');
  const ack = await clickButtonByText(page, 'मैं समझता/समझती हूँ — मेरा प्रश्न भेजें');
  if (!ack) throw new Error('FAIL: could not find the Hindi consent acknowledge button');

  // May hit the state picker (still English state names) or go straight to an answer.
  const outcome = await Promise.race([
    page.waitForSelector('[aria-label="उत्तर"]', { timeout: 280000 }).then(() => 'answer'),
    page
      .waitForFunction(() => document.body.textContent.includes('यह किस राज्य से संबंधित है'), {
        timeout: 280000,
      })
      .then(() => 'needs_state'),
  ]);

  if (outcome === 'needs_state') {
    await shot(page, '04-state-picker');
    await page.select('select', 'Delhi');
    await page.evaluate(() => {
      const btn = [...document.querySelectorAll('button')].find(
        (b) => b.textContent.trim() === 'जारी रखें',
      );
      btn.click();
    });
    await page.waitForSelector('[aria-label="उत्तर"]', { timeout: 280000 });
  }

  await new Promise((r) => setTimeout(r, 500));
  await shot(page, '05-hindi-answer');
  console.log('PASS: real Hindi answer rendered');

  console.log('DONE');
} catch (err) {
  console.error('FAILED:', err);
  await page.screenshot({ path: `${OUT}/hindi-FAILURE.png`, fullPage: true }).catch(() => {});
  process.exitCode = 1;
} finally {
  await browser.close();
}
