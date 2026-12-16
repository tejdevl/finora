const { chromium } = require("playwright-core");
const { randomUUID, randomBytes } = require("crypto");
const assert = require("node:assert/strict");
// Use only the isolated browser fixture server described in README.
function contrast() {
  const style = getComputedStyle(document.documentElement);
  function lum(name) {
    const hex = name.startsWith("#")
      ? name
      : style.getPropertyValue("--" + name).trim();
    return hex
      .slice(1)
      .match(hex.length === 4 ? /./g : /../g)
      .reduce((sum, v, i) => {
        const n = parseInt(v.length === 1 ? v + v : v, 16) / 255;
        return (
          sum +
          [0.2126, 0.7152, 0.0722][i] *
            (n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4)
        );
      }, 0.05);
  }
  const ratios = [];
  for (const fg of ["ink", "text", "accent", "field"])
    for (const bg of ["paper", "bg", "mint"]) {
      if (fg === "field" && bg === "mint") continue;
      const ratio = lum(fg) / lum(bg);
      if (Math.max(ratio, 1 / ratio) < (fg === "field" ? 3 : 4.5))
        ratios.push([fg, bg]);
    }
  return ratios;
}
const errors = [];
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const p = await browser.newPage({
      baseURL: "http://127.0.0.1:5174",
      colorScheme: "light",
    });
    p.setDefaultTimeout(15000);
    p.on("pageerror", (e) => errors.push(e.name));
    p.on("response", (r) => {
      if (r.status() >= 400 && !r.url().endsWith("/refresh/"))
        errors.push(r.status() + " " + new URL(r.url()).pathname);
    });
    const go = async (path) => {
      await p.evaluate((path) => {
        history.pushState(null, "", path);
        dispatchEvent(new PopStateEvent("popstate"));
      }, path);
      await p.waitForURL(path);
      await p.locator("main").waitFor();
      await p.waitForLoadState("networkidle");
      await p.evaluate(() => document.fonts.ready);
    };
    async function check(path) {
      await go(path);
      if (path === "/dashboard")
        await p.locator(".goal-overview").last().waitFor();
      if (path === "/dashboard/reports")
        await p.locator(".range-note").waitFor();
      if (path === "/dashboard/banking")
        await p.locator("[name=bank]").waitFor();
      await p.waitForTimeout(550);
      for (const width of [1440, 1280, 768, 375, 320]) {
        await p.setViewportSize({ width, height: 900 });
        for (const theme of ["light", "dark"]) {
          await p.evaluate(
            (t) => (document.documentElement.dataset.theme = t),
            theme,
          );
          await p.waitForTimeout(100);
          if (path === "/" && width === 1440)
            assert.deepEqual(await p.evaluate(contrast), []);
          if (path === "/dashboard")
            assert.ok(await p.locator(".workbar .bar>.btn svg").isVisible());
          if (
            await p.evaluate(
              () => document.documentElement.scrollWidth > innerWidth,
            )
          )
            errors.push([path, width, theme]);
          if (
            [
              "/",
              "/login",
              "/dashboard",
              "/features",
              "/dashboard/banking",
            ].includes(path) &&
            [1440, 375].includes(width)
          ) {
            await p.screenshot({
              path:
                "../.local/phase10/after-" +
                (path.slice(1).replaceAll("/", "-") || "home") +
                "-" +
                theme +
                "-" +
                width +
                ".png",
              animations: "disabled",
            });
          }
        }
      }
      console.log(path, errors.length);
    }
    await p.goto("/");
    await p.locator("header").waitFor();
    const art = p.locator(".bank");
    await art.hover();
    await p.waitForFunction(() =>
      document.querySelector(".bank").style.getPropertyValue("--reflection"),
    );
    await p.emulateMedia({ reducedMotion: "reduce" });
    await p.waitForFunction(
      () =>
        !document.querySelector(".bank").style.getPropertyValue("--reflection"),
    );
    await p.locator(".actions .btn").first().hover();
    assert.equal(
      await p
        .locator(".actions .btn")
        .first()
        .evaluate((el) => getComputedStyle(el).transform),
      "none",
    );
    await p.emulateMedia({ reducedMotion: "no-preference" });
    console.log("Reflection and reduced motion PASS");
    for (const path of [
      "/",
      "/features",
      "/forgot",
      "/reset",
      "/register",
      "/login",
    ])
      await check(path);
    const email = randomUUID() + "@example.invalid",
      password = randomBytes(30).toString("base64url") + "!Aa2";
    for (const mode of ["register", "login"]) {
      await go("/" + mode);
      await p.locator("[name=email]").fill(email);
      await p.locator("[name=password]").fill(password);
      if (mode === "register") await p.locator("[name=confirm]").fill(password);
      const [result] = await Promise.all([
        p.waitForResponse((r) => r.url().endsWith("/auth/" + mode + "/")),
        p.locator("form button").click(),
      ]);
      console.log(mode, result.status());
      assert.ok(result.ok());
    }
    await p.waitForURL("**/onboarding");
    await check("/onboarding");
    await p.getByText("Skip for now", { exact: true }).click();
    await p.waitForURL("**/dashboard");
    await check("/dashboard");
    {
      const open = p.getByLabel("Open navigation");
      await open.focus();
      await p.keyboard.press("Enter");
      await p.getByLabel("Close navigation").waitFor();
      await p.keyboard.press("Escape");
      assert.ok(await open.evaluate((el) => document.activeElement === el));
      await p.setViewportSize({ width: 1280, height: 840 });
      await p.getByLabel("Collapse sidebar").focus();
      await p.keyboard.press("Space");
      await p.getByLabel("Expand sidebar").waitFor();
      assert.ok(
        await p.locator("#sidebar").evaluate((el) => el.offsetWidth < 100),
      );
      await p.keyboard.press("Space");
      await p.getByLabel("Collapse sidebar").waitFor();
      await go("/dashboard/income");
      await p.getByText("Add income", { exact: true }).click();
      await p.getByLabel("Amount in INR").fill("1234.56");
      await p
        .getByLabel("Description", { exact: true })
        .fill("Synthetic project");
      await p.getByText("Save income", { exact: true }).click();
      await p
        .locator(".entry")
        .filter({ hasText: "Synthetic project" })
        .first()
        .waitFor();
      await go("/dashboard");
      await p
        .locator(".snapshot-data .summary")
        .getByText("₹1,234.56")
        .first()
        .waitFor();
      await p.waitForTimeout(500);
      await p.screenshot({
        path: "../.local/phase10/after-activity.png",
        animations: "disabled",
      });

      for (const route of [
        "banking",
        "banking/upload",
        "banking/history",
        "transactions",
        "income",
        "categories",
        "intelligence",
        "analytics",
        "budgets",
        "goals",
        "recurring",
        "reports",
        "notifications",
      ])
        await check("/dashboard/" + route);
      for (const path of ["/profile", "/settings"]) await check(path);
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})();
