import React, { useState } from "react";
import { request } from "./bridge";

type Proof = {
  mode: string;
  tool: number;
  paths: number[][][];
  margin: number;
  w: number;
  h: number;
  passes: number;
  warnings: string[];
  program: string;
};
export function Mill({
  board,
  margin,
  save,
}: {
  board: string;
  margin: number;
  save: (name: string, contents: string) => void;
}) {
  const [proof, set] = useState<Proof>(),
    [busy, wait] = useState(false),
    [err, error] = useState(""),
    [mode, select] = useState("front"),
    [checked, review] = useState(false);
  const outline = mode === "outline";
  const fields = {
    tool: ["Cutter diameter", outline ? 1 : 0.15],

    depth: ["Total depth", outline ? 1.7 : 0.08],
    step: ["Pass depth", outline ? 0.3 : 0.08],
    safe: ["Safe Z", 3],
    feed: ["XY mm/min", 120],
    plunge: ["Plunge mm/min", 35],
    rpm: ["Spindle rpm", 10000],
    x: ["X available", 100],
    y: ["Y available", 80],
    z: ["Z above surface", 8],
    limit: ["Max depth", 2],
  };
  return (
    <>
      <h2>Isolation and outline · offline proof</h2>
      <p>
        Experimental · straight end mill only. Rectangular boards, no vias or
        zones. G54 zero is the lower-left of oversized stock, Z zero at its top.
        The drill preview uses the same stock coordinates.
      </p>
      <form
        onChange={() => {
          set(undefined);
          review(false);
          error("");
        }}
        onSubmit={async (e) => {
          e.preventDefault();
          const setup = Object.fromEntries(new FormData(e.currentTarget));
          wait(true);
          set(undefined);
          review(false);
          error("");
          try {
            const d = await (
              await request({
                action: "mill",
                board,
                setup: { ...setup, margin },
              })
            ).json();
            if (!d.paths) throw Error(d.error || "Missing toolpath");
            set(d);
          } catch (e) {
            error(String(e));
          } finally {
            wait(false);
          }
        }}
      >
        <fieldset disabled={busy}>
          <select
            aria-label="Mill operation"
            name="mode"
            value={mode}
            onChange={(e) => select(e.target.value)}
          >
            <option value="front">Front isolation</option>
            <option value="back">Back isolation · flip left to right</option>
            <option value="outline">Outline · four 3 mm bridges</option>
          </select>
          <p>
            {outline
              ? "Cutter center runs outside the finished edge. Four uncut bridges retain the board."
              : "One contour pass per depth. Nominal 0.01 mm copper allowance. Confirm actual runout and cutter width."}
          </p>
          <div className="cutfields" key={mode}>
            {Object.entries(fields).map(([key, [name, v]]) => (
              <label key={key}>
                {name}
                <input
                  required
                  name={key}
                  type="number"
                  min=".001"
                  step=".001"
                  defaultValue={v}
                />
              </label>
            ))}
          </div>
          <p>
            All distances in mm. Example settings require independent review.
          </p>
          <button disabled={busy}>
            {busy ? "Checking geometry…" : "Validate milling paths"}
          </button>
        </fieldset>
      </form>
      {err && <p role="alert">{err}</p>}
      {proof && (
        <>
          <p>
            {proof.paths.length} paths · {proof.passes} depth passes · stock{" "}
            {proof.w + proof.margin * 2} × {proof.h + proof.margin * 2} mm
          </p>
          <svg
            style={{ height: 310 }}
            viewBox={`0 0 ${proof.w + 2 * proof.margin} ${proof.h + 2 * proof.margin}`}
          >
            <rect
              x={proof.margin}
              y={proof.margin}
              width={proof.w}
              height={proof.h}
              fill="#152d41"
              stroke="#79a0b9"
              strokeWidth=".15"
            />
            <g
              transform={`translate(0,${proof.h + 2 * proof.margin}) scale(1,-1)`}
            >
              {proof.paths.map((path, i) => (
                <polyline
                  key={i}
                  fill="none"
                  stroke="#54e6c1"
                  strokeLinejoin="round"
                  strokeLinecap="round"
                  strokeWidth={proof.tool}
                  points={path.map((p) => p.join(",")).join(" ")}
                />
              ))}
            </g>
          </svg>
          {proof.warnings.map((w, i) => (
            <p key={i}>{w}</p>
          ))}
          <details>
            <summary>Inspect NC program</summary>
            <pre>{proof.program}</pre>
          </details>
          <p>
            Preview shows cuts only. No fixture, rapid collision, backlash,
            acceleration, spindle ramp or controller validation.
          </p>
          <label>
            <input
              type="checkbox"
              checked={checked}
              onChange={(e) => review(e.target.checked)}
            />
            For independent simulation only. I reviewed origin, travel and
            limits.
          </label>
          <button
            disabled={!checked}
            onClick={() =>
              save("experimental-" + proof.mode + ".nc", proof.program)
            }
          >
            Export NC proof
          </button>
        </>
      )}
    </>
  );
}
