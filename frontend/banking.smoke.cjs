const { chromium } = require("playwright-core");
const { randomUUID } = require("crypto");
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  const p = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  p.setDefaultTimeout(30000);
  const text = (s) => p.getByText(s, { exact: true }),
    click = (s) => text(s).click();
  const email = randomUUID() + "@example.invalid",
    password = randomUUID() + "!Aa";
  let refresh = 0;
  p.on("response", (r) => {
    if (r.url().endsWith("/refresh/") && r.ok()) refresh++;
  });
  try {
    for (const route of ["register", "login"]) {
      await p.goto("http://127.0.0.1:5173/" + route);
      await p.locator("[name=email]").fill(email);
      await p.locator("[name=password]").fill(password);
      if (route === "register")
        await p.locator("[name=confirm]").fill(password);
      await Promise.all([
        p.waitForResponse((r) => r.url().endsWith("/auth/" + route + "/")),
        p.locator("form button").click(),
      ]);
    }
    await click("Skip for now");
    await click("Banking");
    await p.locator("[name=bank]").fill("SBI");
    await p.locator("[name=alias]").fill("Synthetic savings");
    await p.locator("[name=last_four]").fill("0012");
    await click("Save account");
    await p.locator(".vault a").click();
    const file = {
      name: "test.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        "Txn Date,Description,Debit,Credit,Balance\n01/04/2026,Example,10,,90\n02/04/2026,Sample,,30,120",
      ),
    };
    const upload = async () => {
      await p.locator("input[type=file]").setInputFiles(file);
      await click("Read statement");
    };
    await p.route(
      "**/extract/",
      (r) => r.fulfill({ status: 403, json: { detail: "Session expired." } }),
      { times: 1 },
    );
    await upload();
    await click("Preview transactions");
    await text("Confirm import").waitFor();
    if (!refresh) throw Error("no refresh");
    await p
      .locator(".record")
      .first()
      .getByLabel("Description")
      .fill("Corrected example");
    await click("Recheck rows");
    await text("Confirm import").waitFor();
    for (const width of [1280, 768, 375]) {
      await p.setViewportSize({ width, height: 840 });
      if (width === 768) await p.getByLabel("Toggle color theme").click();
      const actual = await p.evaluate(
        () => document.documentElement.scrollWidth,
      );
      console.log("layout", width, actual);
      if (actual > width) throw Error("horizontal overflow");
    }
    await click("Confirm import");
    await text("2 posted").waitFor();
    await click("View transactions →");
    await text("Corrected example").waitFor();
    await click("Import statement");
    await upload();
    await p.getByText(/Already imported/).waitFor();
    await click("Import statement");
    file.buffer = Buffer.from(
      [
        "Date,Description,Debit,Credit",
        "01/04/2026,Example,10,",
        "invalid,Ignore,,5",
        ...Array.from(
          { length: 20 },
          (_, i) => "03/04/2026,Sample,," + (i + 1),
        ),
      ].join("\n"),
    );
    await upload();
    await click("Preview transactions");
    await p.getByLabel("Line 2 decision").selectOption("skip");
    await p.getByLabel("Line 3 decision").selectOption("exclude");
    await click("Recheck rows");
    await text("Confirm import").waitFor();
    await click("Next rows");
    await click("Confirm import");
    await text("20 posted").waitFor();
    await click("Sign out");
    await p.waitForURL("**/login");
    console.log("PASS");
  } catch (e) {
    console.error(
      "Browser check failed",
      e.name,
      new URL(p.url()).pathname,
      e.stack
        .split("\n")
        .filter((line) => line.includes("banking.smoke.cjs"))
        .at(-1),
    );
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
