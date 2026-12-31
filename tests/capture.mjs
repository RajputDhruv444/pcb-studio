import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
});
const page = await browser.newPage({ viewport: { width: 1600, height: 960 } });
page.setDefaultTimeout(60000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const click = (name) => page.getByRole("button", { name, exact: true }).click();
try {
  await page.goto("http://127.0.0.1:8766");
  await page.getByText("Findings · 1").waitFor();
  await click("Basic / Professional");
  await page.getByRole("dialog", { name: "Professional mode" }).waitFor();
  assert(
    await page.getByRole("button", { name: "Gerber viewer" }).isDisabled(),
  );
  await click("Return to Basic");
  await click("Sheet");
  await click("New sheet");
  for (const [key, ref] of [
    ["Header", "J1"],
    ["R", "R1"],
    ["LED", "D1"],
  ]) {
    await click("＋ " + key);
    await page.locator('[data-pin="' + ref + '.1"]').waitFor();
  }
  for (const pin of ["J1.1", "R1.1", "R1.2", "D1.2", "D1.1", "J1.2"])
    await page.locator('[data-pin="' + pin + '"]').click();
  await page.getByText(/0 open pins/).waitFor();
  await click("Check sheet · ERC");
  await page.getByText(/Netlist matched/).waitFor();
  const dl = page.waitForEvent("download");
  await click("Save project");
  const file = await (await dl).path();
  await click("New sheet");
  await page.locator('input[accept*="pcbstudio"]').setInputFiles(file);
  await page.getByText("Sheet · 3 symbols").waitFor();
  await page.locator(".busy").waitFor({ state: "hidden" });
  await click("Generate PCB");
  await page.getByText("Findings · 0").waitFor();
  await click("Basic / Professional");
  const dashboard = page.getByRole("dialog");
  await dashboard.getByText("Create hierarchical project copy").click();
  await dashboard.getByLabel(/R1 ·/).check();
  await dashboard.getByLabel(/D1 ·/).check();
  const exportProject = page.waitForEvent("download");
  await click("Export two-sheet project");
  assert.equal(
    (await exportProject).suggestedFilename(),
    "studio-hierarchy.zip",
  );
  await dashboard
    .getByText(/Hierarchical copy · ERC 0 · DRC 0 · open 0/)
    .waitFor();
  await page.screenshot({ path: "docs/professional.png" });
  const carrier = page.waitForEvent("download");
  await click("Download ESP32-S3 review project");
  assert.equal((await carrier).suggestedFilename(), "carrierS3-review.zip");
  const audio = page.waitForEvent("download");
  await click("Download S3 audio review project");
  assert.equal((await audio).suggestedFilename(), "audioS3-review.zip");
  await click("Return to Basic");
  await click("Sheet");
  await page
    .getByText("R1 · 470R", { exact: true })
    .filter({ visible: true })
    .first()
    .click();
  page.once("dialog", (d) => d.accept("510R"));
  await click("Edit value · 470R");
  await click("Review PCB update");
  await page.getByText("R1: 470R → 510R").waitFor();
  await click("Back up and apply");
  await page.getByText("Export previous project").waitFor();
  await page.waitForFunction(() =>
    localStorage.getItem("pcb.v1").includes("510R"),
  );
  assert(
    JSON.parse(
      await page.evaluate(() => localStorage.getItem("studio.pre-sync")),
    ).board.includes("470R"),
  );
  await click("LED template");
  await page.locator('[data-pin="D1.2"]').waitFor();
  await page
    .getByText(/R1 · 470R/)
    .filter({ visible: true })
    .first()
    .waitFor();
  await page.getByText("0 open pins", { exact: false }).waitFor();
  await page.waitForFunction(
    () =>
      JSON.parse(localStorage.getItem("studio.sheet.v1")).parts[0].nets["1"] ===
      "VCC",
  );
  await page.screenshot({ path: "docs/sheet.png" });
  assert.deepEqual(errors, []);
} catch (e) {
  console.log(errors, (await page.locator("body").innerText()).slice(-1100));
  throw e;
} finally {
  await browser.close();
}
