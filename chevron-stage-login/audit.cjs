const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

async function main() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();
  const failures = [];
  const network = [];
  context.on('response', (response) => {
    const request = response.request();
    const url = new URL(response.url());
    network.push({ host: url.host, path: url.pathname, method: request.method(),
      type: request.resourceType(), status: response.status() });
  });
  page.on('requestfailed', (request) => failures.push({
    host: new URL(request.url()).host,
    error: request.failure()?.errorText,
  }));
  try {
    const response = await page.goto('https://stage.chevrontexacorewards.com/', {
      waitUntil: 'domcontentloaded', timeout: 45000,
    });
    await page.screenshot({ path: '/tmp/chevron-stage-audit/initial.png', fullPage: true });
    console.log(JSON.stringify({
      url: page.url(), status: response?.status(), title: await page.title(),
      text: (await page.locator('body').innerText()).slice(0, 5000),
      controls: await page.locator('a, button, input').evaluateAll((elements) => elements.map((element) => ({
        tag: element.tagName, text: element.textContent?.trim().slice(0, 100),
        type: element.getAttribute('type'), name: element.getAttribute('name'),
        href: element.getAttribute('href'),
      }))),
      cookies: (await context.cookies()).map(({ value, ...metadata }) => metadata),
      failures,
    }, null, 2));
    await page.getByRole('link', { name: /sign up or log in/i }).first().click();
    await page.waitForLoadState('domcontentloaded');
    await page.locator('input:visible').first().waitFor({ timeout: 20000 }).catch(() => {});
    console.log(JSON.stringify({ stage: 'login-entry', url: page.url(),
      text: (await page.locator('body').innerText()).slice(0, 6000),
      controls: await page.locator('a, button, input').evaluateAll((elements) => elements.map((element) => ({
        tag: element.tagName, text: element.textContent?.trim().slice(0, 100),
        type: element.getAttribute('type'), name: element.getAttribute('name'),
        placeholder: element.getAttribute('placeholder'), href: element.getAttribute('href'),
      }))), network,
    }, null, 2));
    await page.screenshot({ path: '/tmp/chevron-stage-audit/login-entry.png', fullPage: true });
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error.message); process.exitCode = 1; });