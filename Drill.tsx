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
        await request({ action: "drillProof", board, setup })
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
    <div className="bench labspace">
      <Mill board={board} save={save} />
      <hr />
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
            {plan.holes.length} holes · {plan.w} × {plan.h} mm ·{" "}
            {plan.travel ?? "—"} mm between selected centers
          </p>
          <svg
            style={{ height: 200 }}
            viewBox={[-1, -1, plan.w + 2, plan.h + 2].join(" ")}
          >
            <rect
              width={plan.w}
              height={plan.h}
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
          <button onClick={() => save("experimental-drill.nc", plan.program!)}>
            Save experimental toolpath
          </button>
        </>
      )}
    </div>
  );
}
