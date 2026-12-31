import React, { useState } from "react";
import { request, native } from "./bridge";
import lesson from "./firmware/uart.c?raw";

type Measurement = {
  serial: string;
  frames: string[];
  elf: string;
  cpu: string;
};
export function Xtensa() {
  const [cpu, select] = useState("esp32"),
    [step, set] = useState(7),
    [sequence, program] = useState("999010"),
    [limit, constrain] = useState(37),
    [busy, wait] = useState(false),
    [err, error] = useState(""),
    [runs, record] = useState<Measurement[]>([]);
  async function run(batch = false) {
    wait(true);
    error("");
    try {
      const r = await request({
        action: "xtensa",
        cpu,
        step,
        ...(batch ? { sequence, limit } : {}),
      });
      const d = await r.json();
      if (!r.ok || !d.serial) throw Error(d.error || "No UART data");
      record((old) => [d, ...old].slice(0, 12));
    } catch (e) {
      error(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <article>
      <h3>Xtensa · UART0 experiment</h3>
      <p>
        Build the supplied bare-metal C program with Espressif GCC and run it in
        QEMU. Send one digit over UART0 and read back a requested servo angle.
        Each run starts a fresh virtual machine.
      </p>
      {native && (
        <p>
          This experiment requires the Debian development environment. The
          Windows host has no Xtensa toolchain.
        </p>
      )}
      <fieldset className="strip" disabled={busy || !!native}>
        <select
          aria-label="Xtensa target"
          value={cpu}
          onChange={(e) => select(e.target.value)}
        >
          <option value="esp32">ESP32</option>
          <option value="esp32s3">ESP32-S3</option>
        </select>
        <label>
          UART digit · {step}
          <input
            type="range"
            min={0}
            max={9}
            step={1}
            value={step}
            onChange={(e) => set(Number(e.target.value))}
          />
        </label>
        <button className="primary" onClick={() => run()}>
          {busy ? "Building and running…" : "Compile and send"}
        </button>
      </fieldset>
      <details>
        <summary>Run a position sequence</summary>
        <p>
          Start at 0°. Each digit requests 20° × digit. The compiled controller
          limits each change and retains its position between commands.
        </p>
        <fieldset className="strip" disabled={busy || !!native}>
          <label>
            UART digits
            <input
              value={sequence}
              maxLength={64}
              onChange={(e) => program(e.target.value)}
            />
          </label>
          <label>
            Degrees per command
            <input
              type="number"
              min={1}
              max={180}
              value={limit}
              onChange={(e) => constrain(Number(e.target.value))}
            />
          </label>
          <button
            disabled={
              !/^[0-9]{1,64}$/.test(sequence) ||
              !Number.isInteger(limit) ||
              limit < 1 ||
              limit > 180
            }
            onClick={() => run(true)}
          >
            Compile and run sequence
          </button>
        </fieldset>
      </details>
      {err && <p role="alert">{err}</p>}
      {runs.length > 0 && (
        <>
          <h3>Received · newest first</h3>
          {runs.map((r, i) => (
            <div className="strip" key={i}>
              <code>
                {r.cpu} {r.serial}
              </code>
              <meter min={0} max={180} value={Number(r.serial.split(":")[1])} />
              {r.frames.length > 1 && (
                <div style={{ flexBasis: "100%" }}>
                  <svg
                    viewBox="0 0 320 96"
                    width="100%"
                    height="120"
                    role="img"
                    aria-label="Reported position in degrees"
                  >
                    <polyline
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      points={[
                        "2,93",
                        ...r.frames.map((f, j) =>
                          [
                            2 + (316 * (j + 1)) / r.frames.length,
                            93 - Number(f.split(":")[1]) / 2,
                          ].join(","),
                        ),
                      ].join(" ")}
                    />
                  </svg>
                  <code style={{ whiteSpace: "normal" }}>
                    {r.frames.join(" ")}
                  </code>
                </div>
              )}
              <small title={r.elf}>ELF SHA-256 · {r.elf.slice(0, 12)}</small>
            </div>
          ))}
          <button onClick={() => record([])}>Clear history</button>
        </>
      )}
      <details>
        <summary>Inspect UART firmware</summary>
        <pre>{lesson}</pre>
      </details>
      <p>
        UART only. No actual servo motion, ESP-IDF, Wi-Fi, Bluetooth, flash
        image or radio model.
      </p>
    </article>
  );
}
