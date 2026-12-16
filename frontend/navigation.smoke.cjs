const origin =
  process.env.FINORA_ISOLATED === "1"
    ? "http://127.0.0.1:5174"
    : "http://127.0.0.1:5173";
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const page = await browser.newPage({
      baseURL: origin,
      colorScheme: "light",
    });
    page.setDefaultTimeout(8000);
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.name));
    async function active(path) {
      await page.waitForURL(path);
      await page
        .locator('header a[aria-current="page"][href="' + path + '"]')
        .waitFor();
      assert.equal(
        await page.locator('header a[aria-current="page"]').count(),
        1,
      );
      assert.equal(await page.evaluate(() => window.scrollY), 0);
    }
    const click = (selector) => page.locator(selector).click();
    const bottom = () =>
      page.evaluate(() =>
        scrollTo({ top: document.body.scrollHeight, behavior: "instant" }),
      );
    await page.goto("/features");
    await active("/features");
    await page.reload();
    await active("/features");
    assert.equal(await page.locator(".catalog article").count(), 11);
    assert.equal(await page.locator(".upcoming article").count(), 0);
    for (const width of [1280, 768, 375, 320]) {
      await page.setViewportSize({ width, height: 800 });
      for (const theme of ["light", "dark"]) {
        await page.locator('html[data-theme="' + theme + '"]').waitFor();
        for (const path of ["/", "/features"]) {
          await click('nav a[href="' + path + '"]');
          await active(path);
          await page.evaluate(() => document.fonts.ready);
          assert.ok(
            await page.evaluate(
              () => document.documentElement.scrollWidth <= innerWidth,
            ),
            path + " overflow at " + width,
          );
        }
        await click("header button");
      }
      console.log("Navigation and themes", width, "PASS");
    }
    await click(".logo");
    await active("/");
    await click('.actions a[href="/features"]');
    await active("/features");
    await bottom();
    await page.goBack();
    await active("/");
    await bottom();
    await page.goForward();
    await active("/features");
    await click('.actions a[href="/register"]');
    await active("/register");
    await click('nav a[href="/"]');
    await click(".catalog-link");
    await active("/features");
    for (const selector of [
      '.actions a[href="/dashboard"]',
      'nav a[href="/dashboard"]',
    ]) {
      await click(selector);
      await active("/login");
      await click('nav a[href="/features"]');
    }
    await click("header .btn");
    await active("/login");
    await click('form a[href="/forgot"]');
    await active("/forgot");
    await click('form a[href="/login"]');
    await active("/login");
    for (const route of [
      "banking",
      "income",
      "budgets",
      "goals",
      "recurring",
      "reports",
      "notifications",
    ]) {
      await click(".logo");
      await click('.features a[href="/dashboard/' + route + '"]');
      await active("/login");
    }
    // One nested dashboard URL exercises the shared guard. Keep hard
    // reloads below the refresh throttle when running both Chrome suites.
    for (const path of [
      "/dashboard/banking/upload",
      "/profile",
      "/settings",
      "/onboarding",
    ]) {
      await page.goto(path);
      await active("/login");
      assert.equal(await page.locator(".dashboard").count(), 0);
    }
    assert.deepEqual(errors, []);
    console.log("History, links and protected routes PASS");
  } finally {
    await browser.close();
  }
})();
