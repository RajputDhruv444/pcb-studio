import {
  CPU,
  avrInstruction,
  AVRIOPort,
  AVRADC,
  adcConfig,
  AVRUSART,
  usart0Config,
  portBConfig,
  portCConfig,
  portDConfig,
  AVRTimer,
  timer0Config,
  timer1Config,
  timer2Config,
} from "avr8js";

export function parseHex(src: string) {
  if (src.length > 160000) throw Error("HEX file exceeds 160 KB");
  const bytes = new Uint8Array(32768).fill(255),
    used = new Set<number>();
  let done = false;
  for (const line of src.trim().split(/\r?\n/)) {
    if (done || !/^:(?:[0-9a-fA-F]{2}){5,260}$/.test(line))
      throw Error("Invalid HEX record");
    const rec = line
      .slice(1)
      .match(/../g)!
      .map((s) => parseInt(s, 16));
    const [n, h, l, t] = rec,
      addr = 256 * h + l;
    if (rec.length !== 5 + n || rec.reduce((a, b) => a + b) % 256)
      throw Error("HEX length or checksum mismatch");
    if (t === 1 && addr === 0 && n === 0) {
      done = true;
      continue;
    }
    if (t === 4 && !addr && n === 2 && !rec[4] && !rec[5]) continue;
    if (t || addr + n > bytes.length)
      throw Error("Requires 32 KB ATmega328P flash data");
    for (let i = 0; i < n; i++) {
      if (used.has(addr + i)) throw Error("Overlapping records");
      used.add(addr + i);
      bytes[addr + i] = rec[i + 4];
    }
  }
  if (!done || !used.has(0) || !used.has(1))
    throw Error("Missing reset vector or end record");
  return Uint16Array.from(
    { length: 16384 },
    (_, i) => bytes[i * 2] + 256 * bytes[i * 2 + 1],
  );
}
export function machine(src: string) {
  const cpu = new CPU(parseHex(src), 2048),
    b = new AVRIOPort(cpu, portBConfig),
    d = new AVRIOPort(cpu, portDConfig);
  new AVRIOPort(cpu, portCConfig);
  for (const config of [timer0Config, timer1Config, timer2Config])
    new AVRTimer(cpu, config);
  const adc = new AVRADC(cpu, adcConfig),
    uart = new AVRUSART(cpu, usart0Config, 16000000);
  let serial = "",
    edges = 0,
    led = false;
  uart.onByteTransmit = (v) => {
    serial = (serial + String.fromCharCode(v)).slice(-256);
  };
  let rising = -1,
    period = 0,
    servoUs = 0,
    high = false;
  b.addListener((value) => {
    const pin = !!(value & 2);
    if (pin !== high) {
      if (pin) {
        if (rising >= 0) period = (cpu.cycles - rising) / 16;
        rising = cpu.cycles;
      } else if (period >= 18000 && period <= 22000) {
        const width = (cpu.cycles - rising) / 16;
        servoUs = width >= 990 && width <= 2010 ? width : 0;
      } else servoUs = 0;
      high = pin;
    }
    const now = !!(value & 32);
    if (now !== led) edges++;
    led = now;
  });
  let distance = 0,
    trigger = -1,
    echoUs = 0,
    lastTrigger = -1600000;
  let bridge = 0,
    last = 0,
    drive = 0;
  function integrate() {
    drive += bridge * (cpu.cycles - last);
    last = cpu.cycles;
  }
  d.addListener((value, old) => {
    if ((value ^ old) & 8) {
      if (value & 8) trigger = cpu.cycles;
      else if (
        trigger >= 0 &&
        cpu.cycles - trigger >= 160 &&
        cpu.cycles - lastTrigger >= 960000
      ) {
        lastTrigger = cpu.cycles;
        echoUs =
          distance >= 2 && distance <= 400 ? Math.round(distance * 58) : 0;
        if (echoUs) {
          cpu.addClockEvent(() => d.setPin(4, true), 3200);
          cpu.addClockEvent(() => d.setPin(4, false), 3200 + echoUs * 16);
        }
      }
    }
    integrate();
    bridge = value & 32 ? Number(!!(value & 64)) - Number(!!(value & 128)) : 0;
  });
  return (ticks: number, button: boolean, volts: number, cm = 0) => {
    distance = cm;
    drive = 0;
    const start = cpu.cycles;
    d.setPin(2, button);
    adc.channelValues[0] = volts;
    const until = cpu.cycles + ticks;
    while (cpu.cycles < until) {
      avrInstruction(cpu);
      cpu.tick();
    }
    integrate();
    return {
      motor: Math.round((100 * drive) / (cpu.cycles - start)),
      echoUs: cpu.cycles - lastTrigger < 1600000 ? echoUs : 0,
      servoUs: cpu.cycles - rising > 480000 ? 0 : servoUs,
      serial,
      led,
      edges,
      cycles: cpu.cycles,
      pc: cpu.pc,
    };
  };
}
