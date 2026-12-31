/// <reference types="vite/client" />
import { LabPack } from "./LabPack";
import React, { useState } from "react";
import { request } from "./bridge";
import type { Drawing } from "./Sheet";
import adder from "./logic/adder.v?raw";
import source from "./logic/and.v?raw";
import fixture from "./logic/and.vcd?raw";

function waveforms(vcd: string) {
  if (typeof vcd !== "string" || vcd.length > 500000)
    throw Error("Requires VCD under 500 KB");
  const signals = new Map<
    string,
    { name: string; events: [number, string][] }
  >();
  let time = 0;
  for (const line of vcd.split(/\r?\n/)) {
    const l = line.trim();
    const match = l.match(/^\$var\s+\S+\s+1\s+(\S+)\s+(\S+)/);
    if (match && signals.size < 12 && !signals.has(match[1]))
      signals.set(match[1], { name: match[2], events: [] });
    if (/^#\d+$/.test(l)) {
      time = Number(l.slice(1));
      if (!Number.isSafeInteger(time)) throw Error("Invalid VCD time");
    }
    if (/^[01xz]/i.test(l)) signals.get(l.slice(1))?.events.push([time, l[0]]);
  }
  if (!time || ![...signals.values()].some((s) => s.events.length))
    throw Error("No timed scalar signals");
  return { signals: [...signals.values()], time };
}
function Logic({
  map,
  reset,
}: {
  map: (hdl?: string) => void;
  reset: () => void;
}) {
  const [hdl, write] = useState(source),
    [wave, set] = useState(() => waveforms(fixture)),
    [name, title] = useState("Icarus 12 · AND testbench"),
    [err, error] = useState("");
  const eligible =
    /^\s*module\s+gate2\s*\(\s*input\s+a\s*,\s*input\s+b\s*,\s*output\s+y\s*\)\s*;\s*assign\s+y\s*=\s*a\s*&\s*b\s*;\s*endmodule\s*$/.test(
      hdl,
    );
  return (
    <>
      <LabPack pack="logic" />
      <h3>Combinational Verilog</h3>
      <button
        onClick={() => {
          write(source);
          reset();
          error("");
        }}
      >
        Two-input gate
      </button>
      <button
        onClick={() => {
          write(adder);
          reset();
          error("");
        }}
      >
        Full adder · sum and carry
      </button>
      <textarea
        aria-label="Verilog"
        rows={4}
        value={hdl}
        onChange={(e) => {
          write(e.target.value);
          reset();
        }}
      />
      {eligible ? (
        <>
          <pre>A B Y 00 → 0 01 → 0 10 → 0 11 → 1</pre>
          <button onClick={() => map()}>Map to SN74LVC1G08DBVR</button>
        </>
      ) : (
        <p>Keep the module ports and edit the Boolean assignments.</p>
      )}
      <button
        onClick={async () => {
          try {
            const r = await request({ action: "simulateHDL", hdl });
            const data = await r.json();
            if (!r.ok || !data.vcd) throw Error(data.error || "No waveform");
            set(waveforms(data.vcd));
            title(
              "Icarus + Yosys · " +
                data.inputs +
                " → " +
                data.outputs +
                " · " +
                data.vector,
            );
            error("");
          } catch (e) {
            error(String(e));
          }
        }}
      >
        Simulate with Icarus
      </button>
      <button className="primary" onClick={() => map(hdl)}>
        Synthesize and map with Yosys
      </button>
      <p>
        gate2 maps AND, NAND, OR, NOR and XOR. logic3 maps up to eight AND, OR,
        XOR or inverter cells. Run simulation to replace the example trace.
      </p>
      <h3>Trace · {name}</h3>
      <label>
        Open SiliconLab JSON or VCD
        <input
          hidden
          type="file"
          accept=".json,.vcd"
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (!f) return;
            try {
              if (f.size > 1000000) throw Error("File exceeds 1 MB");
              const s = await f.text();
              set(
                waveforms(
                  s.trimStart().startsWith("{") ? JSON.parse(s).vcd : s,
                ),
              );
              title(f.name);
              error("");
            } catch (e) {
              error(String(e));
            }
          }}
        />
      </label>
      {err && <b>{err}</b>}
      <p>
        Independent recording · 0 to {wave.time} VCD ticks · first 12 scalar
        signals. Unknown states use the midpoint. No HDL execution in this
        viewer.
      </p>
      {wave.signals.map(({ name, events }, i) => (
        <div className="trace" key={i}>
          {name}
          <svg viewBox="0 0 600 40" preserveAspectRatio="none">
            <path
              stroke="#58dbbd"
              fill="none"
              d={events
                .map(
                  ([t, v], j) =>
                    (j ? "V" : "M" + (600 * t) / wave.time + " ") +
                    (v === "1" ? 6 : v === "0" ? 34 : 20) +
                    "H" +
                    (600 * (events[j + 1]?.[0] ?? wave.time)) / wave.time,
                )
                .join(" ")}
            />
          </svg>
        </div>
      ))}
    </>
  );
}
type Proposal = {
  interpretation?: string;
  vector?: string;
  inputs?: string;
  outputs?: string;
  cells?: string[];
  sheet: Drawing;
  note: string;
  issues: { description: string }[];
};
export function Designer({
  logic,
  open,
}: {
  logic: boolean;
  open: () => void;
}) {
  const [model, configure] = useState("");
  const [text, edit] = useState("5V LED at 5mA"),
    [d, set] = useState<Proposal>(),
    [err, error] = useState(""),
    [busy, wait] = useState(false);
  async function check(description: string, hdl?: string, local = false) {
    wait(true);
    error("");
    set(undefined);
    try {
      const data = await (
        await request(
          hdl === undefined
            ? { action: "propose", description, ...(local ? { model } : {}) }
            : { action: "synthesize", hdl },
        )
      ).json();
      if (!data.sheet) throw Error(data.error || "Unable to generate");
      set(data);
    } catch (e) {
      error(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <div className="bench labspace">
      <h2>{logic ? "Digital Logic" : "AI Designer"}</h2>
      <fieldset disabled={busy}>
        {logic ? (
          <Logic
            map={(hdl) => check("and gate", hdl)}
            reset={() => {
              set(undefined);
              error("");
            }}
          />
        ) : (
          <>
            <p>
              Offline by default. LED supplies 3.3, 5, 9 or 12 V and 1–10 mA.
              Select a pattern to start.
            </p>
            <div className="strip">
              {[
                "5V LED at 5mA",
                "5V divider",
                "5V RC filter",
                "12V to 3.3V divider into 100k",
                "5V low-pass at 1kHz",
                "5V high-pass at 500Hz",
                "Uno ultrasonic alarm",
                "Uno motor driver",
              ].map((s) => (
                <button
                  key={s}
                  onClick={() => {
                    edit(s);
                    set(undefined);
                  }}
                >
                  {s}
                </button>
              ))}
            </div>
            <input
              aria-label="Design description"
              value={text}
              onChange={(e) => {
                edit(e.target.value);
                set(undefined);
              }}
            />
            <button className="primary" onClick={() => check(text)}>
              Propose and check ERC
            </button>
            <details>
              <summary>Optional local Ollama assistant</summary>
              <p>
                Requires a running local Ollama model. Sends only the
                description above to 127.0.0.1:11434. Use a local-only server
                with cloud features disabled. Verify the interpreted circuit and
                ratings before applying.
              </p>
              <input
                aria-label="Installed local model"
                placeholder="Model name and tag"
                value={model}
                onChange={(e) => {
                  configure(e.target.value);
                  set(undefined);
                }}
              />
              <button
                disabled={!model}
                onClick={() => check(text, undefined, true)}
              >
                Interpret locally and check ERC
              </button>
            </details>
          </>
        )}
      </fieldset>
      {busy && <p>Checking KiCad pin mappings and electrical rules…</p>}
      {err && <b>{err}</b>}
      {d && (
        <>
          {d.interpretation && (
            <p>
              Interpreted request · <strong>{d.interpretation}</strong>
            </p>
          )}
          <h3>KiCad netlist matched · {d.issues.length} ERC findings</h3>
          {d.vector && (
            <article>
              <h3>Yosys · {d.cells?.join(" → ")}</h3>
              <pre>
                {d.inputs + " → " + d.outputs + "\n"}
                {Array.from(
                  { length: 2 ** (d.inputs?.length || 2) },
                  (_, i) => {
                    const width = d.outputs?.length || 1;
                    return (
                      i.toString(2).padStart(d.inputs?.length || 2, "0") +
                      " → " +
                      d.vector!.slice(i * width, (i + 1) * width)
                    );
                  },
                ).join("\n")}
              </pre>
            </article>
          )}
          <p>{d.note}</p>
          {d.issues.map((i, n) => (
            <p key={n}>{i.description}</p>
          ))}
          {d.sheet.parts.map((p) => (
            <article key={p.ref}>
              <strong>
                {p.ref} · {p.value}
              </strong>
              <p>{p.fp}</p>
              {Object.entries(p.nets)
                .map(([k, v]) => k + " → " + v)
                .join("   /   ")}
            </article>
          ))}
          <button
            className="primary"
            onClick={() => {
              if (
                !confirm(
                  "Replace the current Basic sheet? Save your existing project first. The PCB stays independent until you generate it.",
                )
              )
                return;
              try {
                localStorage.setItem(
                  "studio.sheet.v1",
                  JSON.stringify(d.sheet),
                );
                open();
              } catch (e) {
                error(String(e));
              }
            }}
          >
            Review in Sheet
          </button>
        </>
      )}
    </div>
  );
}
