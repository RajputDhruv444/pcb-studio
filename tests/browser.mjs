import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
  });
  page.setDefaultTimeout(30000);
  page.on("pageerror", (err) => console.error(err));
  await page.goto("http://127.0.0.1:8766");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.getByText("Findings · 1").waitFor();
  await click("LED indicator");
  await page.getByText("Findings · 3").waitFor();
  await click("Route");
  await click("Route board");
  await page.getByText("Open connections 3 → 0", { exact: false }).waitFor();
  await click("Inspect");
  await page.locator(".projects button").filter({ hasText: "R1" }).click();
  await page.getByText("R1 · 470R").waitFor();
  await page.screenshot({ path: "docs/workspace.png" });
  await page.reload();
  await page.getByText("Recovered board").waitFor();
  await page.getByText("Findings · 0").waitFor();
  await click("Calc");
  assert(await page.getByText("Engineering estimates").isVisible());
} finally {
  await browser.close();
}
