const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const BASE = 'https://stage.chevrontexacorewards.com';
const OUT = '/tmp/chevron-stage-audit';
const NOISE = /doubleclick|google\.com|googleadservices|cookielaw|onetrust|demdex/;

async function main() {
  const browser = await chromium.launch({ headless: true });
  const mobile = process.env.MOBILE === '1';
  const context = await browser.newContext({
    storageState: `${OUT}/state.json`,
    viewport: mobile ? { width: 390, height: 844 } : { width: 1366, height: 900 },
    isMobile: mobile,
  });
  const page = await context.newPage();
  const results = [];
  let calls = [];
  let hosts = {};

  page.on('response', async (response) => {
    const request = response.request();
    const url = new URL(response.url());
    if (url.host !== new URL(BASE).host) hosts[url.host] = (hosts[url.host] || 0) + 1;
    if (!['xhr', 'fetch'].includes(request.resourceType()) || NOISE.test(url.host)) return;
    const setCookie = (await response.headerValues('set-cookie')).map((c) => c.split('=')[0]);
    calls.push(`${request.method()} ${url.host === new URL(BASE).host ? '' : `${url.host}`}${url.pathname.slice(0, 70)} ${response.status()}${setCookie.length ? ` set-cookie[${setCookie}]` : ''}`);
  });

  const cookieNames = async () => (await context.cookies()).map((c) => c.name).sort();

  async function step(name, action) {
    calls = [];
    hosts = {};
    const cookiesBefore = await cookieNames();
    const entry = { name, error: undefined };
    try {
      Object.assign(entry, (await action()) || {});
    } catch (error) {
      entry.error = error.message.split('\n')[0];
    }
    await page.waitForTimeout(2500);
    const cookiesAfter = await cookieNames();
    entry.url = page.url().replace(BASE, '');
    entry.apiCalls = [...new Set(calls)];
    entry.thirdPartyHosts = hosts;
    entry.cookiesAdded = cookiesAfter.filter((c) => !cookiesBefore.includes(c));
    entry.cookiesRemoved = cookiesBefore.filter((c) => !cookiesAfter.includes(c));
    entry.storage = await page.evaluate(() => ({ local: Object.keys(localStorage), session: Object.keys(sessionStorage) })).catch(() => undefined);
    await page.screenshot({ path: `${OUT}/${mobile ? 'm-' : ''}step-${results.length + 1}.png` }).catch(() => {});
    results.push(entry);
    console.log(`#${results.length} ${name} -> ${entry.url}${entry.error ? ` ERR ${entry.error}` : ''}`);
  }

  const visibleText = (selector) => page.locator(selector).first().innerText().then((t) => t.replace(/\s+/g, ' ').slice(0, 300)).catch(() => '');
  const home = () => page.goto(`${BASE}/en_us/home/after-login.html`, { waitUntil: 'networkidle' }).catch(() => {});

  await step('Load logged-in home with saved session', home);

  await step('Open profile dropdown', async () => {
    await page.locator('a.dropdown-toggle__profile').click();
    return {
      menuText: await visibleText('.dropdown-menu:visible'),
      menuLinks: await page.locator('.dropdown-menu:visible a, .dropdown-menu:visible button').evaluateAll((els) => els.map((e) => `${e.innerText.trim()}|${e.getAttribute('href') || ''}`)),
    };
  });

  await step('Open wallet dropdown', async () => {
    await page.locator('a.dropdown-toggle__wallet').click();
    return {
      menuText: await visibleText('.dropdown-menu:visible'),
      menuLinks: await page.locator('.dropdown-menu:visible a, .dropdown-menu:visible button').evaluateAll((els) => els.map((e) => `${e.innerText.trim()}|${e.getAttribute('href') || ''}`)),
    };
  });

  await step('Open Get The App modal', async () => {
    await home();
    await page.locator('a[href="#rewardsModal"]:visible').first().click();
    await page.locator('#rewardsModal').waitFor({ state: 'visible', timeout: 8000 });
    return { modalText: await visibleText('#rewardsModal') };
  });

  await step('Click first offer carousel slide (no activation)', async () => {
    await home();
    // Slides are cloned for looping; pick one actually inside the viewport.
    const box = await page.locator('a.slide-OC:visible').evaluateAll((els) => {
      const hit = els.map((e) => e.getBoundingClientRect()).find((r) => r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight);
      return hit && { x: hit.left + hit.width / 2, y: hit.top + hit.height / 2 };
    });
    if (!box) {
      await page.locator('a.slide-OC:visible').first().scrollIntoViewIfNeeded();
      throw new Error('no offer slide inside viewport');
    }
    await page.mouse.click(box.x, box.y);
    return { modalText: await visibleText('[role=dialog]:visible, .modal:visible'), buttons: await page.locator('[role=dialog]:visible button, .modal:visible button, .modal:visible a').evaluateAll((els) => els.map((e) => e.innerText.trim()).filter(Boolean)) };
  });

  await step('Go to My Rewards', async () => {
    await home();
    await page.getByRole('link', { name: /go to my rewards/i }).first().click();
    await page.waitForLoadState('networkidle').catch(() => {});
    return { text: await visibleText('main, body') };
  });

  for (const [label, path] of [['Station Finder', '/en_us/home/loyalty-station-locator.html'], ['Help & FAQs', '/en_us/home/mobile-app-faqs.html'], ['Contact us', '/en_us/home/loyalty-contact-us.html']]) {
    await step(`Nav: ${label}`, async () => {
      await home();
      await page.locator('a.tab__label:visible', { hasText: label }).first().click();
      await page.waitForLoadState('networkidle').catch(() => {});
      return { loggedInHeaderStillShown: (await page.locator('a.dropdown-toggle__profile').count()) > 0, expectedPath: path };
    });
  }

  await step('Switch to Spanish', async () => {
    await home();
    await page.getByRole('link', { name: /espa/i }).first().click();
    await page.waitForLoadState('networkidle').catch(() => {});
  });

  await step('Hard reload (session persistence)', async () => {
    await page.reload({ waitUntil: 'networkidle' }).catch(() => {});
    return { stillLoggedIn: (await page.locator('a.dropdown-toggle__profile').count()) > 0 };
  });

  if (process.env.LOGOUT === '1') {
    await step('Logout', async () => {
      await home();
      await page.locator('a.dropdown-toggle__profile').click();
      await page.getByText(/log ?out|sign ?out/i).locator('visible=true').first().click();
      await page.waitForLoadState('networkidle').catch(() => {});
      return { text: await visibleText('body') };
    });
    await step('After logout: revisit logged-in URL', async () => {
      await page.goto(`${BASE}/en_us/home/after-login.html`, { waitUntil: 'networkidle' }).catch(() => {});
      return { text: await visibleText('body') };
    });
    await step('After logout: reload home', async () => {
      await page.goto(`${BASE}/`, { waitUntil: 'networkidle' }).catch(() => {});
      return { loggedOutHeader: await visibleText('header, .header') };
    });
  }

  require('fs').writeFileSync(`${OUT}/walk${mobile ? '-mobile' : ''}${process.env.LOGOUT === '1' ? '-logout' : ''}.json`, JSON.stringify(results, null, 2));
  await browser.close();
}

main().catch((error) => { console.error(error.message); process.exit(1); });
