// Run against a local instance in a fresh Chromium context.
const { chromium } = require("playwright");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch();
  try {
    const size = { width: 1440, height: 960 };
    const context = await browser.newContext({
      viewport: size,
      recordVideo: { dir: "test-results", size },
    });
    const page = await context.newPage();
    const wait = (ms = 7000) => page.waitForTimeout(ms);
    const click = (label) =>
      page.getByRole("button", { name: label, exact: true }).click();
    const go = async (n) => {
      await page.locator("nav").getByText(n, { exact: true }).click();
      await wait();
    };
    const bottom = async () => {
      await page.evaluate(() =>
        window.scrollTo({
          top: document.body.scrollHeight,
          behavior: "smooth",
        }),
      );
      await wait();
    };
    await page.goto(process.env.BASE_URL || "http://127.0.0.1:8061");
    await page.getByText("Planning overview").waitFor();
    await wait();
    await go("Imports");
    await page.locator("#files").setInputFiles(
      fs
        .readdirSync("examples")
        .filter((x) => x.endsWith(".csv"))
        .map((x) => "examples/" + x),
    );
    await page.fill("#name", "Stationery sample");
    await page.fill("#provider", "DemandOS synthetic generator");
    await page.check("#synthetic");
    await page.check("#authorized");
    await click("Validate & preview");
    await page.locator("#preview").scrollIntoViewIfNeeded();
    await wait();
    await click("Confirm snapshot");
    await wait(3500);
    await click("Train & build plan");
    await page.getByText("Planner decision").waitFor();
    await wait();
    await go("Models");
    await bottom();
    await go("Forecasts");
    await page.locator("#pick").selectOption({ index: 1 });
    await wait();
    await click("View evidence →");
    await wait();
    await page.getByText("Ask about this line").click();
    await click("Show facts");
    await wait();
    await click("Close ×");
    await go("Inventory");
    await go("Simulator");
    await click("Compare policies");
    await page.getByText("Selected + cost", { exact: true }).waitFor();
    await wait();
    await page.fill("#factor", "1.2");
    await page.fill("#delay", "2");
    await click("Compare policies");
    await wait(9500);
    await go("Replenishment");
    await page.fill("#budget", "650");
    await wait(3000);
    await click("Recalculate plan");
    await page.getByText("Planner decision").waitFor();
    await bottom();
    await page.fill(
      "#note",
      "Reviewed the simulated delay and checked case quantities.",
    );
    await wait();
    await click("Validate & save review");
    await wait();
    await page.getByText(/Export draft CSV/).click();
    await wait(4000);
    await go("Alerts");
    await go("Settings");
    await go("Overview");
    await bottom();
    await context.close();
    await page.video().saveAs("docs/tour.webm");
    console.log("Tour saved");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
