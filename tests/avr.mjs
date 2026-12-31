import { machine, parseHex } from "../firmware/avr.ts";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const read = (i) => readFileSync("firmware/" + i + ".hex", "utf8");
const blink = machine(read(1));
assert.equal(blink(160000, false, 0).led, true);
const d = blink(1600000, false, 0);
assert.equal(d.led, false);
assert.equal(d.serial, "10");
for (const i of [2, 3]) {
  const run = machine(read(i));
  assert.equal(run(320000, false, 0).led, false);
  assert.equal(run(320000, i === 2, i === 3 ? 4 : 0).led, true);
  assert.equal(run(320000, false, 0).led, false);
}
assert.throws(() => parseHex(read(1).replace(/^:10/, ":11")));
assert.throws(() => parseHex(read(1) + read(1)));
console.log("Blink, UART, PD2, ADC0 and HEX validation passed");
const servo = machine(read(4));
for (const voltage of [0, 2.5, 5, 0]) {
  const { servoUs } = servo(1600000, false, voltage);
  assert(Math.abs(servoUs - (1000 + voltage * 200)) < 3);
}
console.log("ATmega328P timer and ADC driven servo pulses passed");
const alarm = machine(read(5));
for (const [cm, expected] of [
  [20, "A"],
  [100, "."],
  [0, "?"],
  [10, "A"],
]) {
  const state = alarm(3200000, false, 0, cm);
  assert.equal(state.serial.at(-1), expected);
  assert.equal(state.led, expected === "A");
  assert.equal(state.echoUs, cm * 58);
}
const motor = machine(read(6));
assert.equal(motor(1600000, false, 0).motor, 0);
assert.ok(motor(1600000, false, 5).motor > 85);
assert.ok(motor(1600000, true, 5).motor < -85);
assert.ok(Math.abs(motor(1600000, false, 2.5).motor - 50) < 10);
console.log("Ultrasonic timing, UART, alarm and bidirectional PWM passed");
