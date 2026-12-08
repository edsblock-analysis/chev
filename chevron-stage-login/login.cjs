const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const { TEST_PHONE, TEST_OTP } = process.env;
if (!TEST_PHONE || !TEST_OTP) throw new Error('Set TEST_PHONE and TEST_OTP');

const redact = (value) => (typeof value === 'string' ? `<${value.length} chars>` : typeof value);

// Records key names and shapes only, never values.
function shape(body) {
  if (!body) return undefined;
  try {
    const json = JSON.parse(body);
    return Object.fromEntries(Object.entries(json).map(([k, v]) => [k, redact(v)]));
  } catch {
    return `<non-json ${body.length} chars>`;
  }
}

async function snapshotStorage(page, context) {
  const web = await page.evaluate(() => ({
    local: Object.keys(localStorage),
    session: Object.keys(sessionStorage),
  }));
  const cookies = (await context.cookies()).map(({ value, ...meta }) => ({ ...meta, valueLength: value.length }));
  return { ...web, cookies };
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
  const page = await context.newPage();
  const calls = [];
  const mark = { phase: 'home' };

  page.on('response', async (response) => {
    const request = response.request();
    const url = new URL(response.url());
    if (!['xhr', 'fetch', 'document'].includes(request.resourceType())) return;
    calls.push({
      phase: mark.phase, method: request.method(), host: url.host, path: url.pathname.split(';')[0].slice(0, 90),
      queryKeys: [...url.searchParams.keys()], type: request.resourceType(), status: response.status(),
      requestShape: shape(request.postData()),
      setCookies: (await response.headerValues('set-cookie')).map((c) => c.split('=')[0]),
    });
  });

  await page.goto('https://stage.chevrontexacorewards.com/', { waitUntil: 'domcontentloaded' });
  await page.waitForLoadState('networkidle').catch(() => {});
  const before = await snapshotStorage(page, context);

  mark.phase = 'open-login';
  await page.getByRole('link', { name: /sign up or log in/i }).first().click();
  mark.phase = 'submit-phone';
  // fill() skips the field's input handlers, so requestOTP never fires; type per key.
  await page.locator('input[name="rewards-phone"]').pressSequentially(TEST_PHONE, { delay: 40 });
  await page.getByRole('button', { name: /agree and continue/i }).first().click();

  mark.phase = 'submit-otp';
  await page.locator('input[name="confCode"]').waitFor({ state: 'visible', timeout: 30000 });
  await page.locator('input[name="confCode"]').pressSequentially(TEST_OTP, { delay: 80 });
  await page.waitForTimeout(8000);
  await page.waitForLoadState('networkidle').catch(() => {});
  await page.screenshot({ path: '/tmp/chevron-stage-audit/after-otp.png', fullPage: true });

  const afterOtp = await snapshotStorage(page, context);
  console.log(JSON.stringify({
    finalUrl: page.url(),
    visibleText: (await page.locator('body').innerText()).slice(0, 2500),
    visibleButtons: await page.locator('button:visible, a:visible').evaluateAll((els) => els.map((e) => e.textContent.trim()).filter(Boolean).slice(0, 60)),
    before, afterOtp, calls,
  }, null, 2));
  await context.storageState({ path: '/tmp/chevron-stage-audit/state.json' });
  await browser.close();
}

main().catch((error) => { console.error(error.message); process.exit(1); });
