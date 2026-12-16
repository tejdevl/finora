const origin =
  process.env.FINORA_ISOLATED === "1"
    ? "http://127.0.0.1:5174"
    : "http://127.0.0.1:5173";
const { chromium } = require("playwright-core");
const { randomUUID, randomBytes } = require("crypto");
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  const p = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  p.setDefaultTimeout(30000);
  const text = (s) => p.getByText(s, { exact: true }),
    click = async (s) => {
      if (
        [
          "Banking",
          "Income Analysis",
          "Budgets",
          "Overview",
          "Recurring Expenses",
          "Reports",
          "Sign out",
        ].includes(s) &&
        p.viewportSize().width <= 1000
      )
        await p.getByLabel("Open navigation").click();
      await text(s).click();
    };
  const email = randomUUID() + "@example.invalid",
    password = randomBytes(30).toString("base64url") + "!Aa2";
  let refresh = 0;
  p.on("response", (r) => {
    if (r.status() === 429)
      console.log("Rate limited", new URL(r.url()).pathname);
    if (r.url().endsWith("/refresh/") && r.ok()) refresh++;
  });
  try {
    for (const route of ["register", "login"]) {
      await p.goto(origin + "/" + route);
      await p.locator("[name=email]").fill(email);
      await p.locator("[name=password]").fill(password);
      if (route === "register")
        await p.locator("[name=confirm]").fill(password);
      const [response] = await Promise.all([
        p.waitForResponse((r) => r.url().endsWith("/auth/" + route + "/")),
        p.locator("form button").click(),
      ]);
      if (!response.ok()) throw Error(route + " returned " + response.status());
      if (route === "register") await p.getByText(/If eligible/).waitFor();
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
          (_, i) =>
            "03/04/2026," +
            (i === 19 ? "Payroll Example" : "Sample") +
            ",," +
            (i + 1),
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
    await click("Income Analysis");
    await p.getByLabel("Month", { exact: true }).fill("2026-04");
    await text("Is this your salary for this month?").waitFor();
    await click("Select Another Transaction");
    await click("Cancel");
    await click("Confirm");
    await text("Salary · ₹20.00").waitFor();
    p.once("dialog", (dialog) => dialog.accept());
    await click("Remove");
    await click("Reject");
    await click("Select deposit");
    const source = p.getByRole("combobox", { name: "Source" });
    const id = await source
      .locator("option")
      .filter({ hasText: "Payroll Example" })
      .getAttribute("value");
    await source.selectOption(id);
    await click("Save income");
    await text("Salary · ₹20.00").waitFor();
    await click("Add income");
    await p.getByLabel("Amount in INR").fill("56.70");
    await p
      .getByLabel("Description", { exact: true })
      .fill("Synthetic project");
    await click("Save income");
    await text("Freelance · ₹56.70").waitFor();
    await p
      .getByRole("combobox", { name: "Bank account" })
      .selectOption({ index: 1 });
    await text(
      "External entries are hidden by this filter. Salary counts only after confirmation.",
    ).waitFor();
    await p.getByRole("combobox", { name: "Bank account" }).selectOption("0");
    await text("Freelance · ₹56.70").waitFor();
    for (const page of ["income", "categories"]) {
      if (page === "categories") {
        await p.locator(".review-note a").click();
        await p.getByLabel("Contains").fill("corrected");
        await click("Save rule");
        await text("Remove rule").waitFor();
        const field = p
          .locator(".entry")
          .filter({ hasText: "Corrected example" })
          .locator("select");
        await field.selectOption("Bills");
        await p
          .locator(".entry")
          .getByText(/Manual correction/)
          .waitFor();
        await click("Reanalyze");
        await p
          .locator(".entry")
          .getByText(/Manual correction/)
          .waitFor();
        if ((await field.inputValue()) !== "Bills")
          throw Error("correction lost");
      }
      for (const width of [1280, 768, 375]) {
        await p.setViewportSize({ width, height: 840 });
        if (width === 768) await p.getByLabel("Toggle color theme").click();
        if (
          (await p.evaluate(() => document.documentElement.scrollWidth)) > width
        ) {
          throw Error("overflow");
        }
        console.log(page, width, "ok");
      }
    }
    await p.locator(".review-note a").click();
    await text("Salary · ₹20.00").waitFor();
    await p
      .locator(".entry")
      .filter({ hasText: "Freelance" })
      .getByRole("button", { name: "Edit" })
      .click();
    await p.getByLabel("Amount in INR").fill("60.80");
    await click("Save income");
    await text("Freelance · ₹60.80").waitFor();
    await p.getByLabel("Month", { exact: true }).fill("2026-05");
    await click("Enter Manually");
    await p.getByLabel("Amount in INR").fill("123.45");
    await p
      .getByLabel("Description", { exact: true })
      .fill("Synthetic external salary");
    await click("Save income");
    await text("Salary · ₹123.45").waitFor();
    await p.getByLabel("Month", { exact: true }).fill("2026-04");
    await text("Salary · ₹20.00").waitFor();
    await click("Budgets");
    await p.locator(".balance-plan b.plan-title").waitFor();
    const period = p.getByLabel("Month", { exact: true });
    await period.fill("2026-04");
    await text("Overall budget · 2026-04")
      .or(text("Monthly budget · 2026-04"))
      .waitFor();
    const create = p.locator(".limit-fields").first();
    await create.locator("select[name=category]").selectOption("Bills");
    await create.locator("input").fill("12.50");
    await create.locator("select[name=scope]").selectOption("series");
    await click("Add budget");
    await text("Bills · ₹10.00 of ₹12.50").waitFor();
    const layout = async (width, area = "budgets") => {
      await p.setViewportSize({ width, height: 840 });
      for (const theme of [1, 2]) {
        await p.getByLabel("Toggle color theme").click();
        if (
          (await p.evaluate(() => document.documentElement.scrollWidth)) > width
        )
          throw Error(area + " overflow");
      }
      console.log(area, width, "ok");
    };
    await layout(1280);
    await create.locator("input").fill("15");
    await click("Add budget");
    await text("Overall budget · 2026-04").waitFor();
    await period.fill("2026-05");
    await text("Bills · ₹0.00 of ₹12.50").waitFor();
    await layout(768);
    await click("Dismiss");
    await click("Show Overall suggestion");
    const suggestion = p.locator(".ideas input");
    await suggestion.fill("19.99");
    await click("Accept");
    await text("Overall · ₹0.00 of ₹19.99").waitFor();
    await p.getByRole("button", { name: "Edit Bills" }).click();
    await p.locator(".limit-row input").fill("0");
    await click("Save changes");
    await text("Bills · ₹0.00 of ₹0.00").waitFor();
    await layout(375);
    await period.fill("2026-06");
    await text("Bills · ₹0.00 of ₹12.50").waitFor();
    p.once("dialog", (d) => d.accept());
    await click("Copy previous month");
    await text("Overall · ₹0.00 of ₹19.99").waitFor();
    p.once("dialog", (d) => d.accept());
    await p.getByRole("button", { name: "Delete Overall" }).click();
    await text("Budgeted categories · 2026-06").waitFor();
    await click("Overview");
    await text("Manage budgets").waitFor();
    await click("Manage goals");
    await layout(1280, "goals");
    await click("New goal");
    const form = p.locator("dialog");
    await form.locator("[name=name]").fill("Synthetic trip");
    await form.locator("[name=target]").fill("40");
    await form.locator("[name=initial]").fill("10");
    await form.locator("[name=deadline]").fill("2030-04-01");
    await form.locator("[name=category]").selectOption("Travel");
    await form.locator("[name=icon]").selectOption("Plane");
    await click("Save goal");
    await text("25%").first().waitFor();
    await layout(1280, "saved goal");
    await p.getByLabel("Search goals").fill("absent");
    await p.getByText(/No matching goals/).waitFor();
    await p.getByLabel("Search goals").fill("");
    await p.getByLabel("Sort by", { exact: true }).selectOption("Priority");
    await click("Contribute");
    await form.locator("[name=amount]").fill("30");
    const posting = form
      .locator("option")
      .filter({ hasText: "2026-04-02" })
      .first();
    await form
      .locator("[name=posting]")
      .selectOption(await posting.getAttribute("value"));
    await click("Save entry");
    await p.locator(".savings-card").getByText("Completed").waitFor();
    await layout(768, "goals");
    await click("Withdraw");
    await form.locator("[name=amount]").fill("5");
    await form.locator("[name=note]").fill("Synthetic withdrawal");
    await click("Save entry");
    await click("History (2)");
    await layout(375, "goals");
    await p.locator(".allocation").first().getByText("Edit entry").click();
    await form.locator("[name=amount]").fill("6");
    p.once("dialog", (d) => d.accept());
    await click("Save entry");
    await p
      .locator(".goal-track strong")
      .filter({ hasText: "34.00" })
      .waitFor();
    await click("Archive");
    await p.getByText(/No matching goals/).waitFor();
    await p.getByLabel("Status", { exact: true }).selectOption("Archived");
    await click("Restore");
    await p.getByText(/No matching goals/).waitFor();
    await p.getByLabel("Status", { exact: true }).selectOption("Current");
    await click("Edit goal");
    await form.locator("[name=name]").fill("Synthetic holiday");
    await click("Save goal");
    await text("Synthetic holiday").waitFor();
    await click("Overview");
    await p
      .locator(".goal-overview")
      .getByText(/Synthetic holiday/)
      .waitFor();
    await click("Manage goals");
    await click("History (2)");
    p.once("dialog", (d) => d.accept());
    await p.locator(".allocation").first().getByText("Delete entry").click();
    await text("History (1)").waitFor();
    p.once("dialog", (d) => d.dismiss());
    await click("Delete goal");
    p.once("dialog", (d) => d.accept());
    await click("Delete goal");
    await p.getByText(/Create your first goal/).waitFor();
    await click("Banking");
    await p.locator(".vault a").first().click();
    const today = new Intl.DateTimeFormat("sv-SE", {
      timeZone: "Asia/Kolkata",
    }).format(new Date());
    const day = new Date(today + "T00:00:00Z");
    file.buffer = Buffer.from(
      [
        "Date,Description,Debit,Credit",
        ...[3, 2, 1].map((n) => {
          const date = new Date(
            Date.UTC(day.getUTCFullYear(), day.getUTCMonth() - n, 7),
          );
          return (
            date.toISOString().slice(0, 10) +
            ",Example Electricity," +
            (120 + n) +
            ","
          );
        }),
      ].join("\n"),
    );
    await upload();
    await click("Preview transactions");
    await click("Confirm import");
    await text("3 posted").waitFor();
    await click("Recurring Expenses");
    await text("Edit suggestion").waitFor();
    await layout(1280, "recurring");
    await click("Edit suggestion");
    await form.locator("[name=name]").fill("Synthetic power");
    await click("Confirm suggestion");
    await text("Matched debits (3)").waitFor();
    await click("New plan");
    await form.locator("[name=name]").fill("Synthetic video");
    await form.locator("[name=amount]").fill("50");
    await form.locator("[name=reminder]").check();
    await click("Save plan");
    await p.locator(".bill-card").getByText("Synthetic video").waitFor();
    await layout(768, "recurring");
    await p.getByLabel("Search plans").fill("video");
    await click("Pause");
    await p.locator(".bill-card .tag").getByText("Paused").waitFor();
    await click("Resume");
    await p.locator(".bill-card .tag").getByText("Active").waitFor();
    await click("Edit plan");
    await form.locator("[name=amount]").fill("55");
    await click("Save plan");
    await p.locator(".bill-card strong").filter({ hasText: "55.00" }).waitFor();
    await layout(375, "recurring");
    await p
      .getByLabel("Payment status", { exact: true })
      .selectOption("Due Today");
    await p.locator(".bill-scroll").getByText("Due Today").waitFor();
    await click("Overview");
    await p
      .locator(".goal-overview")
      .getByText(/Synthetic video/)
      .waitFor();
    await click("Manage recurring expenses");
    await p.getByLabel("Search plans").fill("video");
    p.once("dialog", (d) => d.accept());
    await click("Cancel plan");
    await p.locator(".bill-card .tag").getByText("Cancelled").waitFor();
    await click("Reports");
    const report = p.locator(".reports");
    await report.locator(".range-note").waitFor();
    await report.getByLabel("Month", { exact: true }).fill("2026-04");
    await click("Run report");
    await report
      .locator(".range-note")
      .getByText(/2026-04-01/)
      .waitFor();
    await report.locator(".report-metrics").getByText("₹80.80").waitFor();
    await report.locator(".recharts-pie-sector").first().waitFor();
    await report.locator(".recharts-bar-rectangle").first().waitFor();
    await report.locator(".recharts-line-dot").first().waitFor();
    for (const width of [1280, 768, 375, 320]) {
      await layout(width, "reports");
      if (process.env.FINORA_REPORT_PREVIEW && width !== 320) {
        await report.scrollIntoViewIfNeeded();
        await p.screenshot({
          path: process.env.FINORA_REPORT_PREVIEW + width + ".png",
          fullPage: true,
        });
      }
    }
    await p.setViewportSize({ width: 1280, height: 840 });
    await report
      .locator(".recharts-pie-sector path")
      .first()
      .hover({ position: { x: 80, y: 12 } });
    await report
      .locator(".report-donut .recharts-tooltip-wrapper")
      .waitFor({ state: "visible" });
    await p.emulateMedia({ media: "print" });
    const printed = await p.pdf({ format: "A4" });
    if (printed.length < 1000) throw Error("print failed");
    await p.emulateMedia({ media: "screen" });
    await click("Next");
    await report.getByText(/11–20 of/).waitFor();
    await report.getByLabel("Search transactions").fill("Corrected");
    await report.getByText("Corrected example", { exact: true }).waitFor();
    for (const file of ["pdf", "xlsx", "csv"]) {
      const [download] = await Promise.all([
        p.waitForEvent("download"),
        click(file.toUpperCase()),
      ]);
      if (
        !download.suggestedFilename().endsWith("." + file) ||
        (await download.failure())
      )
        throw Error("download failed");
      await download.delete();
    }
    await report
      .getByRole("combobox", { name: "Period", exact: true })
      .selectOption("quarterly");
    await report.getByLabel("Year", { exact: true }).fill("2026");
    await report
      .getByRole("combobox", { name: "Quarter", exact: true })
      .selectOption("1");
    await report
      .getByRole("combobox", { name: "Bank account" })
      .selectOption({ index: 1 });
    await click("Run report");
    await report
      .locator(".range-note")
      .getByText(/Synthetic savings.*2026-06-30/)
      .waitFor();
    await report
      .getByRole("combobox", { name: "Period", exact: true })
      .selectOption("yearly");
    await click("Run report");
    await report
      .locator(".range-note")
      .getByText(/2026-12-31/)
      .waitFor();
    await report
      .getByRole("combobox", { name: "Period", exact: true })
      .selectOption("custom");
    await report.locator("[name=start]").fill("2001-01-01");
    await report.locator("[name=end]").fill("2001-01-05");
    await click("Run report");
    await text("No activity recorded").waitFor();
    console.log("Reports filters, charts, table and downloads PASS");
    await p.locator(".alert-bell button").click();
    await p
      .locator(".alert-menu")
      .getByText(/Statement imported/)
      .first()
      .waitFor();
    await click("View all notifications");
    const inbox = p.locator(".inbox");
    await inbox.locator("article").first().waitFor();
    await click("Preferences");
    await inbox.getByLabel("Budget threshold").selectOption("90");
    await inbox.getByLabel("Remind me").selectOption("7");
    for (const width of [1280, 768, 375, 320])
      await layout(width, "notifications");
    await click("Save preferences");
    await text("Preferences saved.").waitFor();
    await click("Check now");
    await inbox.locator('[aria-pressed="true"]:enabled').waitFor();
    await inbox.getByLabel("Notification type").selectOption("statement");
    await inbox.getByLabel("Search notifications").fill("imported");
    await inbox.getByRole("button", { name: "Search", exact: true }).click();
    await click("Mark all read");
    await p.getByLabel("Notifications, 0 unread").waitFor();
    await inbox.getByRole("button", { name: "Read", exact: true }).click();
    await inbox.getByRole("button", { name: "Mark unread" }).first().click();
    await p.getByLabel("Notifications, 1 unread").waitFor();
    await click("Unread (1)");
    await inbox
      .getByRole("button", { name: "Mark read", exact: true })
      .waitFor();
    p.once("dialog", (dialog) => dialog.accept());
    await inbox.getByLabel("Delete Statement imported").click();
    await text("No matching notifications").waitFor();
    console.log("Notification workflow PASS");
    await p.setViewportSize({ width: 1280, height: 840 });
    await p.locator('nav a[href="/features"]').click();
    await p.locator('.actions a[href="/dashboard"]').click();
    await p.locator('aside .active[href="/dashboard"]').waitFor();
    for (const path of [
      "transactions",
      "goals",
      "recurring",
      "reports",
      "notifications",
      "budgets",
    ]) {
      const link = p.locator('aside a[href="/dashboard/' + path + '"]');
      await link.click();
      await p
        .locator('aside .active[href="/dashboard/' + path + '"]')
        .waitFor();
      await p.locator('nav .active[href="/dashboard"]').waitFor();
    }
    await p.reload();
    await p.locator('aside .active[href="/dashboard/budgets"]').waitFor();
    for (const path of ["/profile", "/settings"]) {
      await p.locator('aside a[href="' + path + '"]').click();
      await p.locator('header .active[href="' + path + '"]').waitFor();
      await p.locator('nav a[href="/dashboard"]').click();
    }
    await click("Sign out");
    await p.waitForURL("**/login");
    console.log("PASS");
  } catch (e) {
    console.error(
      "Browser check failed",
      e.message.match(/^(register|login) returned [0-9]+$/)?.[0] || "",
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
