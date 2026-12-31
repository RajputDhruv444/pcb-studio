import { Mill } from "./Mill";
import React, { useState } from "react";
import { request } from "./bridge";
type Plan = {
  w: number;
  h: number;
  holes: number[][];
  program?: string;
  travel?: number;
};
export function Drill({
  board,
  save,
}: {
  board: string;
  save: (n: string, v: string) => void;
}) {
  const [margin, stock] = useState("4"),
    [side, face] = useState("front");
  const valid =
    Number(margin) >= 1 &&
    Number(margin) <= 30 &&
    /^\d+(\.\d{1,3})?$/.test(margin);
  return (
    <div className="bench labspace">
      <h2>Stock registration · G54</h2>
      <label>
        Shared stock margin (mm){" "}
        <input
          type="number"
          min="1"
          max="30"
          step=".001"
          value={margin}
          onChange={(e) => stock(e.target.value)}
        />
      </label>
      <p>
        Zero at the lower-left of the stock, Z zero at the top. Center the board
        with equal margins. Flip about the vertical centerline for rear cuts.
        Use repeatable alignment pins or stops. Cut the outline last.
      </p>
      {valid ? (
        <>
          <Mill
            key={margin + board}
            board={board}
            save={save}
            margin={Number(margin)}
          />
          <hr />
          <label>
            Drill face{" "}
            <select value={side} onChange={(e) => face(e.target.value)}>
              <option value="front">Front</option>
              <option value="back">Rear · flipped left to right</option>
            </select>
          </label>
          <DrillProof
            key={side + margin + board}
            board={board}
            save={save}
            side={side}
            margin={Number(margin)}
          />
        </>
      ) : (
        <p role="alert">Enter 1–30 mm with up to three decimals.</p>
      )}
    </div>
  );
}
function DrillProof({
  board,
  save,
  margin,
  side,
}: {
  board: string;
  save: (n: string, v: string) => void;
  margin: number;
  side: string;
}) {
  const [plan, set] = useState<Plan>(),
    [err, fail] = useState(""),
    [busy, wait] = useState(false),
    [tool, choose] = useState("");
  async function calculate(setup?: object) {
    set(undefined);
    wait(true);
    fail("");
    try {
      let d = await (
        await request({ action: "drillProof", board, setup, margin, side })
      ).json();
      if (!d.holes) throw Error(d.error || "Invalid result");
      set(d);
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <div>
      <h2>CNC Milling · round drills</h2>
      <p>
        Experimental dry-run only · KiCad metric Excellon · two-layer rectangle
        without vias. G54 origin at lower-left on top surface, positive Z up.
        Use a separate program per diameter. No machine connection.
      </p>
      <button
        disabled={busy}
        onClick={() => {
          choose("");
          calculate();
        }}
      >
        Inspect drill geometry
      </button>
      {err && <b>{err}</b>}
      {busy && <p>Checking Excellon against pads…</p>}
      {plan && (
        <>
          <p>
            {plan.holes.length} holes · stock {plan.w} × {plan.h} mm ·{" "}
            {plan.travel ?? "—"} mm between selected centers
          </p>
          <svg
            style={{ height: 200 }}
            viewBox={[-1, -1, plan.w + 2, plan.h + 2].join(" ")}
          >
            <rect
              x={margin}
              y={margin}
              width={plan.w - 2 * margin}
              height={plan.h - 2 * margin}
              stroke="#60a8a2"
              fill="#102b36"
              strokeWidth=".15"
            />
            <polyline
              points={plan.holes
                .filter((h) => h[2] === +tool)
                .map((h) => h[0] + "," + (plan.h - h[1]))
                .join(" ")}
              strokeWidth=".14"
              stroke="#58dfc6"
              fill="none"
            />
            {plan.holes.map(([x, y, d], i) => (
              <circle
                key={i}
                cx={x}
                cy={plan.h - y}
                r={d / 2}
                fill={+tool === d ? "#60ffe0" : "#ffb75f"}
              />
            ))}
          </svg>
        </>
      )}
      <form
        onChange={() =>
          set((p) => p && { ...p, program: undefined, travel: undefined })
        }
        onSubmit={(e) => {
          e.preventDefault();
          calculate(Object.fromEntries(new FormData(e.currentTarget)));
        }}
      >
        <fieldset disabled={busy || !plan}>
          <label>
            Drill mm
            <select
              name="tool"
              required
              value={tool}
              onChange={(e) => choose(e.target.value)}
            >
              <option value="">Select</option>
              {Array.from(new Set(plan?.holes.map((h) => h[2]))).map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
          </label>
          {Object.entries({
            x: "Travel X mm",
            y: "Travel Y mm",
            z: "Available Z above stock mm",
            safe: "Clearance Z mm",
            depth: "Drill depth mm",
            limit: "Max allowed depth mm",
            feed: "Plunge mm/min",
            rpm: "Spindle RPM",
          }).map(([k, v]) => (
            <label key={k}>
              {v}
              <input
                required
                type="number"
                name={k}
                min=".001"
                step=".001"
                style={{ width: 90 }}
              />
            </label>
          ))}
          <button>Validate settings</button>
        </fieldset>
      </form>
      {plan?.program && (
        <>
          <p>
            Inspect work offsets, clamps, tool, material, travel and controller
            dialect. Simulate offline before any air cut. G54 must already be
            set. No automatic spindle ramp or collision check.
          </p>
          <pre>{plan.program}</pre>
          <button
            onClick={() =>
              save(`experimental-${side}-drill-${tool}mm.nc`, plan.program!)
            }
          >
            Save experimental toolpath
          </button>
        </>
      )}
    </div>
  );
}
