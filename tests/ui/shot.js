// Screenshots of the panel with the data of the integration test.
//   UI_DUMP=1 pytest -q tests/test_integration.py -k panel
//   python3 -m http.server 8765 --bind 127.0.0.1   (repository root)
//   node tests/ui/shot.js [out-dir]                (Playwright, Chromium)
const { chromium, devices } = require("playwright");

const BASE = "http://127.0.0.1:8765/tests/ui/index.html";
const out = process.argv[2] ?? ".";
const tabs = ["overview", "zones", "trends", "service"];

(async () => {
  const browser = await chromium.launch();
  await Promise.all([
    ["desktop", { viewport: { width: 1280, height: 860 } }, ""],
    ["dark", { viewport: { width: 1280, height: 860 } }, "?dark&idle&empty"],
    ["tablet", { viewport: { width: 800, height: 1100 } }, "?open"],
    ["phone", { ...devices["iPhone 14"] }, "?narrow&open"],
    ["both", { viewport: { width: 1280, height: 860 } }, "?both"],
    ["bothdark", { viewport: { width: 1280, height: 860 } }, "?both&dark"],
    ["bothphone", { ...devices["iPhone 14"] }, "?both&narrow&dark"],
  ].map(async ([name, options, query]) => {
    const page = await (await browser.newContext({ ...options, reducedMotion: name.startsWith("both") ? "no-preference" : "reduce" })).newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.stack));
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.goto(BASE + query);
    await page.waitForFunction(() => window.panel?.shadowRoot.querySelector(".view"), null, { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(400);
    for (const tab of tabs) {
      await page.evaluate((key) => panel.setTab(key), tab);
      await page.waitForTimeout(100);
      await page.screenshot({ path: `${out}/${name}-${tab}.png` });
      const wide = await page.evaluate(() => { const v = panel.shadowRoot.querySelector(".view"); return v.scrollWidth - v.clientWidth; });
      if (wide > 0) errors.push(`${tab} is ${wide}px too wide`);
      if (await page.evaluate(() => /undefined|NaN|\{zone\}|_/.test(panel.shadowRoot.querySelector(".view").textContent))) errors.push(`${tab} has a raw text`);
    }
    // The longer ranges.
    await page.evaluate(() => panel.setTab("trends"));
    for (const label of ["7 Tage", "30 Tage"]) {
      await page.getByRole("button", { name: label }).click();
      await page.waitForTimeout(300);
      await page.screenshot({ path: `${out}/${name}-${label[0]}.png`, fullPage: true });
      if (await page.evaluate(() => /undefined|NaN|Invalid/.test(panel.shadowRoot.querySelector(".view").textContent))) errors.push(`${label} has a raw text`);
    }
    await page.evaluate(() => { const v = panel.shadowRoot.querySelector(".view"); v.scrollTop = v.scrollHeight; });
    await page.screenshot({ path: `${out}/${name}-heat.png` });
    // The fans turn only where motion is welcome, and keep their node.
    await page.evaluate(() => panel.setTab("overview"));
    const turn = () => page.evaluate(() => panel.shadowRoot.querySelector(".scheme .fan.on g")?.getAttribute("transform"));
    const before = await turn();
    await page.evaluate(() => { window.node = panel.shadowRoot.querySelector(".scheme"); panel.update(); });
    await page.waitForTimeout(700);
    if (name !== "dark" && (before !== await turn()) !== name.startsWith("both")) errors.push("fan motion");
    if (!await page.evaluate(() => node === panel.shadowRoot.querySelector(".scheme"))) errors.push("scheme rebuilt");
    await page.screenshot({ path: `${out}/${name}-moving.png` });
    // Change a setting; while locked the buttons are gone or disabled.
    await page.evaluate(() => panel.setTab("zones"));
    const plus = page.getByRole("button", { name: "Zuluft +" });
    if (query.includes("open")) {
      await plus.first().click();
      await plus.first().click();
      await page.getByRole("button", { name: "Comfort", exact: true }).last().click();
      await page.waitForTimeout(1200);
    } else if (await plus.count() || await page.getByRole("button", { name: "Comfort", exact: true }).first().isEnabled()) errors.push("not locked");
    console.log(name, JSON.stringify(await page.evaluate(() => window.calls)));
    console.log(name, "errors:", errors);
  }));
  await browser.close();
})();
