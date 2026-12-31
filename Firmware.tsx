/// <reference types="vite/client" />
import { Xtensa } from "./Xtensa";
import { LabPack } from "./LabPack";
import React, { useEffect, useRef, useState } from "react";
import { request } from "./bridge";
import { parseHex } from "./firmware/avr";
import blink from "./firmware/1.hex?raw";
import buttonHex from "./firmware/2.hex?raw";
import adc from "./firmware/3.hex?raw";
import code from "./firmware/lab.c?raw";
import servo from "./firmware/4.hex?raw";
import alarm from "./firmware/5.hex?raw";
import motor from "./firmware/6.hex?raw";
const samples = [blink, buttonHex, adc, servo, alarm, motor];
const initial = {
  servoUs: 0,
  echoUs: 0,
  motor: 0,
  led: false,
  serial: "",
  edges: 0,
  cycles: 0,
  pc: 0,
};
export function Firmware() {
  const [selection, choose] = useState(0),
    [source, edit] = useState(code),
    [hex, setHex] = useState(blink),
    [playing, set] = useState(false),
    [result, update] = useState(initial),
    [button, press] = useState(false),
    [cm, range] = useState(20),
    [volts, change] = useState(0),
    [error, fail] = useState("");
  const [compiling, build] = useState(false),
    [built, stamp] = useState("");
  async function compile() {
    stop();
    build(true);
    stamp("");
    try {
      const data = await (
        await request({ action: "compileAVR", source, example: selection + 1 })
      ).json();
      if (!data.hex) throw Error(data.error || "Compilation failed");
      parseHex(data.hex);
      setHex(data.hex);
      stamp("Loaded HEX · avr-gcc " + data.compiler + " · press Start");
    } catch (e) {
      fail(String(e) + " · previous HEX retained");
    } finally {
      build(false);
    }
  }
  const worker = useRef<Worker | null>(null);
  useEffect(() => () => worker.current?.terminate(), []);
  useEffect(() => {
    worker.current?.postMessage({ input: true, button, volts, cm });
  }, [button, volts, cm]);
  function stop() {
    worker.current?.terminate();
    worker.current = null;
    set(false);
    update(initial);
    fail("");
  }
  function play() {
    if (!worker.current) {
      const w = new Worker(new URL("./firmware/runner.ts", import.meta.url), {
        type: "module",
      });
      worker.current = w;
      w.onmessage = ({ data }) => {
        if (data.error) {
          stop();
          fail(data.error);
        } else update(data);
      };
      w.onerror = () => {
        stop();
        fail("Emulator stopped unexpectedly. Reset or choose a different HEX.");
      };
      w.postMessage({ hex });
      w.postMessage({ input: true, button, volts, cm });
    }
    worker.current.postMessage({ play: !playing });
    set(!playing);
  }
  return (
    <div className="bench labspace">
      <h2>Firmware Lab</h2>
      <Xtensa />
      <LabPack pack="avr" />
      <h3>ATmega328P · interactive bench</h3>
      <p>AVR8js · ATmega328P · 16 MHz virtual time · Uno pin labels</p>
      <fieldset disabled={compiling} className="strip">
        <select
          aria-label="Firmware example"
          value={selection}
          onChange={(e) => {
            stop();
            stamp("");
            choose(+e.target.value);
            setHex(samples[+e.target.value]);
          }}
        >
          {[
            "LED blink",
            "Button → LED",
            "Analog threshold",
            "Servo · A0 → D9",
            "Ultrasonic alarm · D3/D4 → D13",
            "H-bridge · A0 speed and D2 reverse",
          ].map((s, i) => (
            <option key={s} value={i}>
              {s}
            </option>
          ))}
          {selection === 6 && <option value={6}>Imported HEX</option>}
        </select>
        <label>
          Import HEX
          <input
            hidden
            type="file"
            accept=".hex"
            onChange={async (e) => {
              let f = e.target.files?.[0];
              if (!f) return;
              stop();
              if (!f.size || f.size > 160000)
                return fail("Choose a nonempty HEX under 160 KB");
              stamp("");
              choose(6);
              setHex(await f.text());
            }}
          />
        </label>
        <button className="primary" onClick={play}>
          {playing ? "Pause" : result.cycles ? "Resume" : "Start"}
        </button>
        <button onClick={stop}>Stop / reset</button>
      </fieldset>
      {error && <b>{error}</b>}
      <div className="labgrid">
        <article>
          <h3>Virtual inputs</h3>
          <label>
            Ultrasonic target · {cm ? cm + " cm" : "no echo"}
            <input
              type="range"
              aria-label="Ultrasonic distance"
              min={0}
              max={400}
              step={2}
              value={cm}
              onChange={(e) => range(+e.target.value)}
            />
          </label>
          <p>
            D3 trigger → D4 echo · {result.echoUs} µs. Alarm below 30 cm. UART A
            = near, . = clear, ? = timeout.
          </p>
          <p>
            H-bridge D5 enable · D6/D7 direction · signed drive {result.motor}%
          </p>
          <meter min={-100} max={100} value={result.motor} />
          <small>
            Ideal pulse timing and logic only. No acoustic reflections or motor
            dynamics.
          </small>
          <label>
            <input
              type="checkbox"
              checked={button}
              onChange={(e) => press(e.target.checked)}
            />
            D2 · PD2 button
          </label>
          <p>A0 · ADC0 {volts.toFixed(2)} V</p>
          <input
            aria-label="ADC voltage"
            type="range"
            min={0}
            max={5}
            step={0.05}
            value={volts}
            onChange={(e) => change(+e.target.value)}
          />
        </article>
        <article>
          <h3>Virtual output</h3>
          <strong>
            <span className={result.led ? "lamp lit" : "lamp"} /> D13 ·{" "}
            {result.led ? "HIGH" : "LOW"}
          </strong>
          <p>PB5 · {result.edges} transitions</p>
          <h3>D9 · servo command</h3>
          {result.servoUs ? (
            <>
              <meter min={1000} max={2000} value={result.servoUs} />
              <p>
                {result.servoUs.toFixed(1)} µs ·{" "}
                {Math.max(
                  0,
                  Math.min(180, (result.servoUs - 1000) * 0.18),
                ).toFixed(1)}
                ° requested
              </p>
            </>
          ) : (
            <p>Waiting for 1–2 ms pulses at 50 Hz</p>
          )}
          <p>Measured from PB1. No mechanical load model.</p>
        </article>
      </div>
      <article>
        <h3>USART0 · transmitted bytes</h3>
        <code>{result.serial || "Waiting for output"}</code>
      </article>
      <p>
        {(result.cycles / 16000).toFixed(2)} ms · {result.cycles} cycles · PC 0x
        {result.pc.toString(16)}
      </p>
      <details>
        <summary>AVR C editor and compiler</summary>
        <p>
          Trusted local lessons only · ATmega328P. Select an example before
          compiling. Editing leaves the current HEX unchanged.
        </p>
        <button disabled={compiling || selection === 6} onClick={compile}>
          {compiling ? "Compiling…" : "Compile and load HEX"}
        </button>
        <p role="status">{built}</p>
        <button
          onClick={() => {
            const link = document.createElement("a");
            link.download = "lab.hex";
            link.href = URL.createObjectURL(
              new Blob([hex], { type: "text/plain" }),
            );
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 30000);
          }}
        >
          Export loaded HEX
        </button>
        <textarea
          aria-label="AVR C source"
          rows={15}
          value={source}
          disabled={compiling}
          onChange={(e) => {
            edit(e.target.value);
            stamp("Source changed · recompile to update HEX");
          }}
        />
        <button
          onClick={() => {
            const link = document.createElement("a");
            link.download = "lab.c";
            link.href = URL.createObjectURL(
              new Blob([source], { type: "text/plain" }),
            );
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 30000);
          }}
        >
          Export C
        </button>
      </details>
      <p>
        Execution is isolated from the PCB and SPICE. No bootloader, radio or
        physical hardware connection.
      </p>
    </div>
  );
}
