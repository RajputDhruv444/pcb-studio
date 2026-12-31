import React, { useState } from "react";
import { request } from "./bridge";
type Result = { mode: string; deck: string; rows: number[][] };
export function Lab({
  board,
  nets,
  save,
}: {
  board: string;
  nets: string[];
  save: (name: string, data: string) => void;
}) {
  const [model, setModel] = useState("");
  const [fixture, select] = useState("board");
  const [d, result] = useState<Result>(),
    [err, error] = useState(""),
    [waiting, busy] = useState(false),
    [probe, index] = useState(0),
    [ch, channel] = useState(1);
  const nodes = Array.from(new Set(nets.filter((n) => n && n !== "GND")));
  const ac = d?.mode === "ac",
    rows = d?.rows || [];
  const xs = rows.map((r) => (ac ? Math.log10(r[0]) : r[0])),
    ys = rows.map((r) =>
      ac && ch === 1 ? 20 * Math.log10(Math.max(r[1], 1e-15)) : r[ch],
    );
  const lo = Math.min(...ys),
    hi = Math.max(...ys);
  const X = (i: number) =>
    40 + (620 * (xs[i] - xs[0])) / (xs[xs.length - 1] - xs[0] || 1);
  const Y = (i: number) => 240 - (210 * (ys[i] - lo)) / (hi - lo || 1);
  const unit = ch === 1 ? (ac ? "dB" : "V") : ch === 2 ? "A" : "°";
  return (
    <div className="bench">
      <h2>Signal lab</h2>
      <p>
        {fixture === "diode"
          ? "1 kΩ series resistor and diode to ground. Probe anode voltage."
          : ["pnp", "pmos"].includes(fixture)
            ? "High-side 5 V switch with 1 kΩ load to ground. Sweep input 0–5 V."
            : fixture === "mosfet"
              ? "Generic NMOS switch · 5 V rail and 1 kΩ drain load. Sweep gate 0–5 V. Independent of the PCB."
              : fixture === "junctions"
                ? "Approximate PCB model · LED D5 red or DO-35 silicon, pad 1 cathode and 2 anode. Verify actual polarity and ratings."
                : fixture === "npn"
                  ? "Generic NPN switch test circuit · independent of the PCB. 5 V rail, 1 kΩ collector, 10 kΩ base. Probe collector voltage. Select DC sweep."
                  : "ngspice · ideal R, L and C with GND. Try the battery monitor with VIN → OUT. Two-pin headers are open terminals. AC uses 1 V. Transient uses a 250 Hz pulse."}
      </p>
      <form
        onChange={() => {
          result(undefined);
          error("");
        }}
        onSubmit={async (e) => {
          e.preventDefault();
          busy(true);
          error("");
          index(0);
          channel(1);
          try {
            const data = await request({
              board,
              fixture,
              model,
              action: "simulate",
              ...Object.fromEntries(new FormData(e.currentTarget)),
            });
            const r = await data.json();
            if (!data.ok || r.error)
              throw Error(r.error || "Simulation failed");
            result(r);
          } catch (err) {
            error(String(err));
          } finally {
            busy(false);
          }
        }}
      >
        <fieldset disabled={waiting}>
          <select
            aria-label="Circuit model"
            value={fixture}
            onChange={(e) => {
              select(e.target.value);
              setModel("");
            }}
          >
            <option value="board">PCB · passive</option>
            <option value="junctions">PCB · RLC + generic diodes</option>
            <option value="mosfet">NMOS switch fixture</option>
            <option value="diode">Diode fixture</option>
            <option value="pnp">PNP switch fixture</option>
            <option value="pmos">PMOS switch fixture</option>
            <option value="npn">NPN switch fixture</option>
          </select>
          {!["board", "junctions"].includes(fixture) && (
            <details>
              <summary>External SPICE model</summary>
              <p>
                Optional single numeric .model card with + continuations. Use
                the selected device type. Level 1 MOS only. Clear to restore the
                generic model. No includes, commands or subcircuits.
              </p>
              <input
                type="file"
                accept=".mod,.lib,.txt,.cir"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  if (file.size > 8192) {
                    error("Model exceeds 8 KB");
                    return;
                  }
                  setModel(await file.text());
                  result(undefined);
                }}
              />
              <textarea
                aria-label="SPICE model card"
                maxLength={8192}
                rows={4}
                value={model}
                onChange={(e) => setModel(e.target.value)}
              />
            </details>
          )}
          <select aria-label="Analysis" name="mode">
            <option value="op">DC operating point</option>
            <option value="dc">DC sweep</option>
            <option value="ac">AC · 1 Hz – 1 MHz</option>
            <option value="tran">Transient · 5 ms</option>
          </select>
          {(fixture === "board" || fixture === "junctions") &&
            ["source", "probe"].map((k) => (
              <label key={k}>
                {k}
                <select name={k} defaultValue={k === "source" ? "VIN" : "OUT"}>
                  {nodes.map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
            ))}
          <label>
            V
            <input
              style={{ width: 80 }}
              type="number"
              step="any"
              min=".001"
              max="50"
              name="volts"
              defaultValue="5"
              required
            />
          </label>
          <button className="primary">
            {waiting ? "Solving…" : "Simulate"}
          </button>
        </fieldset>
      </form>
      {err && <b>{err}</b>}
      {d && (
        <>
          <h3>Probe · {rows.length} samples</h3>
          <article>
            {rows[probe][0].toPrecision(5)}{" "}
            {ac ? "Hz" : d.mode === "tran" ? "s" : "V input"}　 ·　
            {rows[probe][1].toPrecision(5)} V　 ·　
            {(1000 * rows[probe][2]).toPrecision(5)} mA from source{" "}
            {ac
              ? " · " + rows[probe][3].toFixed(2) + "°"
              : d.mode === "op"
                ? " · " +
                  (rows[probe][0] * rows[probe][2] * 1000).toPrecision(4) +
                  " mW supplied"
                : ""}
          </article>
          {rows.length > 1 && (
            <>
              <select
                aria-label="Channel"
                value={ch}
                onChange={(e) => channel(+e.target.value)}
              >
                <option value={1}>Voltage {ac ? "gain" : ""}</option>
                <option value={2}>Source current</option>
                {ac && <option value={3}>Phase</option>}
              </select>
              <p>
                {lo.toPrecision(4)} – {hi.toPrecision(4)} {unit} ·{" "}
                {ac ? "log frequency" : "linear"} · move slider to sample
              </p>
              <svg style={{ height: 260 }} viewBox="0 0 700 270">
                <polyline
                  points={rows.map((_, i) => X(i) + "," + Y(i)).join(" ")}
                  fill="none"
                  stroke="#63e3c4"
                  strokeWidth="2"
                />
                <circle cx={X(probe)} cy={Y(probe)} r="5" fill="#ffbd68" />
              </svg>
              <input
                style={{ width: "100%" }}
                type="range"
                min="0"
                max={rows.length - 1}
                value={probe}
                onChange={(e) => index(+e.target.value)}
              />
            </>
          )}
          <button
            onClick={() =>
              save(
                "signals.csv",
                "axis,volts,source_amps,phase_deg\n" +
                  rows.map((r) => r.join(",")).join("\n"),
              )
            }
          >
            ↓ Measurements CSV
          </button>
          <pre>{d.deck}</pre>
        </>
      )}
    </div>
  );
}
