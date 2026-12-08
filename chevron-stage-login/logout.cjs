const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('fs');

const BASE = 'https://stage.chevrontexacorewards.com';
const OUT = '/tmp/chevron-stage-audit';

async function main() {
  const browser = await chromium.launch({ headless: true });
  const stateFile = `${OUT}/state.json`;
  const context = await browser.newContext({ storageState: stateFile, viewport: { width: 1366, height: 900 } });
  const page = await context.newPage();
  const seen = [];
  let apiShape;

  page.on('request', (request) => {
    if (request.url().includes('/bin/chevron/rewards/userrewarddata')) apiShape = { body: request.postData(), contentType: request.headers()['content-type'] };
  });

  page.on('response', async (response) => {
    const request = response.request();
    const url = new URL(response.url());
    if (url.host !== new URL(BASE).host || ['image', 'font', 'stylesheet', 'script'].includes(request.resourceType())) return;
    const headers = await response.headersArray();
    seen.push({
      method: request.method(), path: url.pathname.slice(0, 80), type: request.resourceType(), status: response.status(),
      // Cookie names plus attribute flags only; values are dropped.
      setCookie: headers.filter((h) => h.name.toLowerCase() === 'set-cookie').map((h) => h.value.replace(/=[^;]*/, '=<v>').replace(/Expires=[^;]*/i, (m) => m)),
      location: headers.find((h) => h.name.toLowerCase() === 'location')?.value,
    });
  });

  const snapshot = async () => ({
    cookies: (await context.cookies()).filter((c) => c.name.startsWith('ctr_')).map((c) => c.name).sort(),
    local: await page.evaluate(() => Object.keys(localStorage)),
    session: await page.evaluate(() => Object.keys(sessionStorage)),
  });

  await page.goto(`${BASE}/en_us/home/after-login.html`, { waitUntil: 'networkidle' }).catch(() => {});
  const tokenCookies = (await context.cookies()).filter((c) => /^ctr_(access|refresh)Token$/.test(c.name));
  await context.storageState({ path: `${OUT}/state-live.json` });
  const before = await snapshot();
  const urlBefore = page.url();

  seen.length = 0;
  await page.locator('a.dropdown-toggle__profile').click();
  const logout = page.locator('.dropdown-menu:visible').getByText(/^\s*log ?out\s*$/i).first();
  const logoutMarkup = await logout.evaluate((e) => ({ tag: e.tagName, href: e.getAttribute('href'), id: e.id, cls: e.className.toString().slice(0, 60) })).catch(() => null);
  await logout.click();
  await page.waitForLoadState('networkidle').catch(() => {});
  await page.waitForTimeout(4000);
  const after = await snapshot();
  const logoutRequests = seen.slice();

  const afterText = (await page.locator('body').innerText()).replace(/\s+/g, ' ').slice(0, 220);
  const urlAfter = page.url();
  const headerLoggedIn = (await page.locator('a.dropdown-toggle__profile:visible').count()) > 0;

  seen.length = 0;
  await page.goto(`${BASE}/en_us/home/after-login.html`, { waitUntil: 'networkidle' }).catch(() => {});
  const revisit = { url: page.url().replace(BASE, ''), loggedInHeader: (await page.locator('a.dropdown-toggle__profile:visible').count()) > 0, text: (await page.locator('body').innerText()).replace(/\s+/g, ' ').slice(0, 160) };

  // Replay the pre-logout tokens in a clean context to see if the server still accepts them.
  const replayContext = await browser.newContext();
  await replayContext.addCookies(tokenCookies.map(({ name, value, domain, path, secure, httpOnly, sameSite }) => ({ name, value, domain, path, secure, httpOnly, sameSite })));
  const replay = {};
  for (const endpoint of ['userrewarddata', 'getprofile']) {
    const r = await replayContext.request.post(`${BASE}/bin/chevron/rewards/${endpoint}`, {
      data: apiShape?.body, headers: { 'content-type': apiShape?.contentType, 'x-requested-with': 'XMLHttpRequest' }, failOnStatusCode: false,
    });
    const body = (await r.text()).slice(0, 4000);
    let shape = 'non-json';
    try { shape = Object.keys(JSON.parse(body)).join(','); } catch { /* keep default */ }
    replay[endpoint] = { status: r.status(), bytes: body.length, jsonKeys: shape };
  }
  // Control: same replay while the session is still valid, to compare against.
  const liveContext = await browser.newContext({ storageState: `${OUT}/state-live.json` }).catch(() => null);
  if (liveContext) {
    const r = await liveContext.request.post(`${BASE}/bin/chevron/rewards/userrewarddata`, { data: apiShape?.body, headers: { 'content-type': apiShape?.contentType, 'x-requested-with': 'XMLHttpRequest' }, failOnStatusCode: false });
    const text = (await r.text()).slice(0, 4000);
    let shape = 'non-json';
    try { shape = Object.keys(JSON.parse(text)).join(','); } catch { /* keep default */ }
    replay.control_beforeLogoutTokens_validSession = { status: r.status(), jsonKeys: shape };
  }

  console.log(JSON.stringify({ urlBefore: urlBefore.replace(BASE, ''), logoutMarkup, before, after, urlAfter: urlAfter.replace(BASE, ''), headerLoggedIn, afterText, logoutRequests, revisit, replay }, null, 1));
  await browser.close();
}

main().catch((error) => { console.error(error.message); process.exit(1); });
