import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
});
const page = await browser.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
const click = (name) => page.getByRole("button", { name, exact: true }).click();
page.setDefaultTimeout(60000);
try {
  await page.goto("http://127.0.0.1:8766");
  await page.getByText("Findings · 1").waitFor();
  for (const [width, height] of [
    [1093, 614],
    [1366, 768],
    [1920, 1080],
  ]) {
    await page.setViewportSize({ width, height });
    assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth));
  }
  await page.keyboard.press("Control+k");
  await page.getByLabel("Find command").fill("Firmware");
  await page.keyboard.press("Enter");
  await page.getByText("AVR C editor and compiler").click();
  await click("Compile and load HEX");
  await page.getByText(/Loaded HEX · avr-gcc 14/).waitFor();
  await page.getByText("AVR C editor and compiler").click();
  await click("Start");
  await page.getByText("D13 · HIGH").waitFor();
  await click("Pause");
  await page.getByLabel("Firmware example").selectOption("1");
  await click("Start");
  await page.getByText("D2 · PD2 button").click();
  await page.getByText("D13 · HIGH").waitFor();
  await click("Pause");
  await page.screenshot({ path: "docs/firmware.png" });
  await page.getByLabel("Firmware example").selectOption("4");
  await click("Start");
  await page.getByText(/D4 echo · 1160 µs/).waitFor();
  await page.getByText("D13 · HIGH").waitFor();
  await click("Pause");
  await page.getByLabel("Ultrasonic distance").scrollIntoViewIfNeeded();
  await page.screenshot({ path: "docs/sonar.png" });
  await click("Compile and send");
  await page.getByText("esp32 >7:140").waitFor();
  await page.getByLabel("Xtensa target").selectOption("esp32s3");
  await click("Compile and send");
  await page.getByText("esp32s3 >7:140").waitFor();
  await page.screenshot({ path: "docs/xtensa.png" });
  await page.getByText("Run a position sequence").click();
  await click("Compile and run sequence");
  await page
    .getByText(">9:037 >9:074 >9:111 >0:074 >1:037 >0:000", { exact: true })
    .waitFor();
  await click("Robotics");
  await click("Arduino_UNO_R3");
  await page.getByText(/28 · D13/).waitFor();
  await click("Digital Logic");
  await click("Map to SN74LVC1G08DBVR");
  await page.getByText(/KiCad netlist matched/).waitFor();
  await page
    .getByLabel("Verilog")
    .fill(
      "module gate2(input a,input b,output y); assign y = a ^ b; endmodule",
    );
  await click("Simulate with Icarus");
  await page.getByText(/Icarus \+ Yosys .*0110/).waitFor();
  await page.screenshot({ path: "docs/logic-wave.png" });
  await click("Synthesize and map with Yosys");
  await page
    .getByText(/SN74LVC1G86DBVR/)
    .first()
    .waitFor();
  await click("Full adder · sum and carry");
  await click("Synthesize and map with Yosys");
  await page.getByText(/5 discrete LVC gates/).waitFor();
  await click("AI Designer");
  await click("Uno ultrasonic alarm");
  await click("Propose and check ERC");
  await page.getByText(/Uno 5 V logic only/).waitFor();
  await page.screenshot({ path: "docs/robot-kit.png" });
  await click("5V LED at 5mA");
  await click("Propose and check ERC");
  await page.getByText(/KiCad netlist matched/).waitFor();
  page.once("dialog", (d) => d.accept());
  await click("Review in Sheet");
  await page.locator('[data-pin="D1.2"]').waitFor();
  await click("Generate PCB");
  await page.getByText("Findings · 0").waitFor();
  await click("CNC Milling");
  await click("Inspect drill geometry");
  await page.getByText(/6 holes/).waitFor();
  await page.getByLabel("Drill face").selectOption("back");
  await click("Inspect drill geometry");
  await page.getByText(/6 holes · stock/).waitFor();
  await click("Lab");
  await page.getByLabel("Circuit model").selectOption("npn");
  await page.getByLabel("Analysis").selectOption("dc");
  await click("Simulate");
  await page.getByText("Probe · 101 samples").waitFor();
  await page.getByLabel("Circuit model").selectOption("pmos");
  await page.getByText("External SPICE model").click();
  await page
    .getByLabel("SPICE model card")
    .fill(".model lab PMOS(level=1 vto=-1.5 kp=1m)");
  await click("Simulate");
  await page.getByText("Probe · 101 samples").waitFor();
  await page.screenshot({ path: "docs/spice-card.png" });
  await click("Inspect");
  await page
    .locator("header input[type=file]")
    .setInputFiles("examples/pair/pair.kicad_pcb");
  await page.getByText("TP4", { exact: true }).first().waitFor();
  await page.getByText("Pair length and skew").click();
  await click("Check pair rules");
  await page.getByText("Pair run · 0 findings · 0 open").waitFor();
  await page.getByLabel("minimum length (mm)").fill("31");
  await click("Check pair rules");
  await page.getByText("Pair run · 2 findings · 0 open").waitFor();
  await click("CNC Milling");
  await click("Validate milling paths");
  await page.getByText(/2 paths · 1 depth passes/).waitFor();
  await page.getByLabel("Mill operation").selectOption("outline");
  await click("Validate milling paths");
  await page.getByText(/4 paths · 6 depth passes/).waitFor();
  await page.getByLabel("More example boards").selectOption("fanout");
  await click("Inspect");
  await page.getByText("Findings · 2").waitFor();
  await page.getByText("Pair length and skew").click();
  await page.getByLabel("Route an aligned pair").check();
  await click("Preview pair route");
  await page.getByText("DATA_P · 30.4142 mm").waitFor();
  await click("Apply matched pair");
  await page.getByText("Findings · 0").waitFor();
  assert.deepEqual(errors, []);
  console.log("Workspace acceptance passed");
} catch (e) {
  console.log(errors, (await page.locator("body").innerText()).slice(-900));
  throw e;
} finally {
  await browser.close();
}
