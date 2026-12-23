const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 960 },
    });
    const errors = [];
    page.on("pageerror", (e) => {
      console.log(e);
      errors.push(e.message);
    });
    page.setDefaultTimeout(22000);
    await page.goto(process.env.BASE_URL || "http://127.0.0.1:8061");
    const click = (label) =>
      page.getByRole("button", { name: label, exact: true }).click();
    const go = async (name) => {
      await page.locator("nav").getByText(name, { exact: true }).click();
      await page.waitForTimeout(100);
    };
    await page.getByText("Planning overview").waitFor();
    if (process.env.CAPTURE)
      await page.screenshot({ path: "docs/overview.png" });
    await page.locator("#location").selectOption("South");
    await page.locator(".list button").first().click();
    await page.getByText("Ask about this line").click();
    await click("Show facts");
    await page.locator("#facts").getByText(/Run /).waitFor();
    await click("Open forecast");
    await page.getByText("Daily estimates").waitFor();
    for (const n of [
      "Models",
      "Inventory",
      "Alerts",
      "Catalog",
      "Settings",
      "Simulator",
    ])
      await go(n);
    await click("Compare policies");
    await page.getByText("Selected + cost", { exact: true }).waitFor();
    await page.getByText(/Paired comparison/).waitFor();
    await go("Imports");
    await page.locator("#files").setInputFiles(
      fs
        .readdirSync("examples")
        .filter((x) => x.endsWith(".csv"))
        .map((x) => "examples/" + x),
    );
    await page.fill("#name", "Paper shop");
    await page.fill("#provider", "Test fixture");
    await page.check("#synthetic");
    await page.check("#authorized");
    await click("Validate & preview");
    await click("Confirm snapshot");
    await page.getByText(/Snapshot saved/).waitFor();
    await click("Train & build plan");
    await page.getByText("Planner decision").waitFor();
    const input = page.locator("[data-line]").first();
    const qty = await input.inputValue();
    const budget = await page.inputValue("#budget");
    const save = page.locator('[data-action="review"]');
    await page.fill("#budget", "0");
    assert(await save.isDisabled());
    await page
      .getByText(/Recalculate the plan/)
      .first()
      .waitFor();
    await page.fill("#budget", budget);
    await input.fill("1");
    await page.fill("#note", "case test");
    await page.getByText(/Invalid pack/).waitFor();
    assert(await save.isDisabled());
    await input.fill(qty);
    await page.getByText(/remaining ·/).waitFor();
    await click("Validate & save review");
    const download = page.waitForEvent("download");
    await page.getByText(/Export draft CSV/).click();
    assert(
      fs
        .readFileSync(await (await download).path(), "utf8")
        .includes("NOT SUBMITTED"),
    );
    await page.setViewportSize({ width: 390, height: 844 });
    await go("Overview");
    assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth));
    await go("Settings");
    page.once("dialog", (dialog) => dialog.accept());
    await click("Delete private workspace");
    await page.getByText("Planning overview").waitFor();
    assert.equal(
      (
        await (
          await page.request.get(new URL("/api/v1/workspace", page.url()).href)
        ).json()
      ).objects.length,
      0,
    );
    assert.deepEqual(errors, []);
    console.log("Browser workflow passed");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
