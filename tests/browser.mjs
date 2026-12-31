import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
  });
  page.setDefaultTimeout(60000);
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  await page.goto("http://127.0.0.1:8766");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.getByText("Findings · 1").waitFor();
  await click("LED indicator");
  await page.getByText("Findings · 3").waitFor();
  await click("Route");
  await click("Route board");
  await page.getByText("Open connections 3 → 0", { exact: false }).waitFor();
  await click("3D");
  await click("Load KiCad models");
  await page.getByText("KiCad GLB · 3 component models").waitFor();
  await page
    .getByRole("button", { name: "Bottom view", exact: true })
    .waitFor();
  await page.locator("canvas").waitFor();
  const capture = page.waitForEvent("download");
  await click("Export GLB");
  assert.equal((await capture).suggestedFilename(), "assembly.glb");
  await page.screenshot({ path: "docs/assembly-view.png" });
  await click("Inspect");
  await page.locator(".projects button").filter({ hasText: "R1" }).click();
  await page.getByText("R1 · 470R").waitFor();
  await page.screenshot({ path: "docs/workspace.png" });
  await page.reload();
  await page.getByText("Recovered board").waitFor();
  await page.getByText("Findings · 0").waitFor();
  await click("Calc");
  assert(await page.getByText("Engineering estimates").isVisible());
  await click("Library");
  await click("Timer:NE555P");
  await page.getByText("8 · VCC · power_in").waitFor();
  await page.screenshot({ path: "docs/library.png" });
  await page.getByLabel("More example boards").selectOption("monitor");
  await page.getByText("Components · 4").waitFor();
  await click("Lab");
  await page.getByLabel("Analysis").selectOption("ac");
  await click("Simulate");
  await page.getByText("Probe · 241 samples").waitFor();
  await page.screenshot({ path: "docs/lab.png" });
  await click("BOM");
  await page.getByLabel("price").first().fill("1.25");
  await page.getByText(/priced subtotal [12]\.\d+/).waitFor();
  await page.locator(".projects summary").click();
  page.once("dialog", (d) => d.accept("Monitor baseline"));
  await click("Save revision");
  await page.getByText("Monitor baseline", { exact: false }).first().waitFor();
  await click("Signal bridge");
  await page.getByText("Findings · 1").waitFor();
  await click("Restore");
  await page.getByText("Components · 4").waitFor();
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
