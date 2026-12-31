import React, { useState, useRef, useEffect } from "react";
import { createPortal } from "react-dom";
import { request } from "./bridge";

type Pin = [string, string, string, number, number];
type Item = {
  ref: string;
  value: string;
  key: string;
  fp: string;
  x: number;
  y: number;
  angle: number;
  mirror: boolean;
  nets: Record<string, string>;
  pins: Pin[];
};
export type Drawing = {
  version: 1;
  id: string;
  parts: Item[];
  w: number;
  h: number;
};
const storage = "studio.sheet.v1";
const palette = [
  [
    "Device:R",
    "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",
    "R",
    "470R",
  ],
  ["Device:LED", "LED_THT:LED_D5.0mm", "D", "Red"],
  [
    "Connector_Generic:Conn_01x02",
    "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "J",
    "5V",
  ],
  ["Device:C", "Capacitor_THT:C_Disc_D10.0mm_W2.5mm_P5.00mm", "C", "100nF"],
  [
    "Device:L",
    "Inductor_THT:L_Axial_L11.0mm_D4.5mm_P15.24mm_Horizontal_Fastron_MECC",
    "L",
    "1mH",
  ],
  ["Device:D", "Diode_THT:D_DO-35_SOD27_P10.16mm_Horizontal", "D", "Diode"],
  ["Timer:NE555P", "Package_DIP:DIP-8_W7.62mm", "U", "NE555P"],
];
const empty = (): Drawing => ({
  version: 1,
  id: crypto.randomUUID(),
  parts: [],
  w: 55,
  h: 40,
});
export function draft(): Drawing {
  return JSON.parse(localStorage.getItem(storage) || "null") || empty();
}
async function api(data: object) {
  const r = await request(data);
  const d = await r.json();
  if (!r.ok || d.error)
    throw Error(d.error || d.detail || "Sheet operation failed");
  return d;
}
function fresh(parts: Item[], prefix: string) {
  let i = 1;
  while (parts.find((p) => p.ref === prefix + i)) i++;
  return prefix + i;
}
const clamp = (v: number, max: number) =>
  Math.max(40, Math.min(max, Math.round(v / 5) * 5));
function glyph(p: Item) {
  switch (p.key) {
    case "Device:R":
      return <path d="M0 -38V-24 H-10V24H10V-24H0 M0 24V38" />;
    case "Device:C":
      return <path d="M0 -38V-5M-22 -5H22M-22 5H22M0 5V38" />;
    case "Device:L":
      return (
        <path d="M0 -38V-24a8 8 0 0 1 0 16a8 8 0 0 1 0 16a8 8 0 0 1 0 16V38" />
      );
    case "Device:D":
    case "Device:LED":
      return (
        <path
          d={
            "M-38 0H-12V-15V15M-12 0L12 -15V15ZM12 0H38" +
            (p.key === "Device:LED"
              ? "M-8 -13l-14 -14h7m-7 0v7M2 -17l-14 -14h7m-7 0v7"
              : "")
          }
        />
      );
    case "Connector_Generic:Conn_01x02":
      return <path d="M-51 0H0M-51 25.4H0M-14 -12H14V38H-14Z" />;
    default:
      return <rect x="-34" y="-20" width="68" height="40" rx="6" />;
  }
}
function pos(p: Item, pin: Pin) {
  let x = pin[3] * 10,
    y = pin[4] * 10;
  for (let a = 0; a < p.angle; a += 90) [x, y] = [y, -x];
  return [p.x + (p.mirror ? -x : x), p.y + y];
}
export function Sheet({
  restoreBoard,
  selected,
  pick,
  generate,
  board,
  save,
  zoom,
}: {
  restoreBoard: (raw: string) => void;
  selected: string;
  pick: (s: string) => void;
  generate: (s: Drawing, count: number, auto: boolean) => void;
  board: string;
  save: (name: string, data: string) => void;
  zoom: number;
}) {
  const [s, set] = useState(draft),
    [message, tell] = useState(""),
    [busy, wait] = useState(false),
    [first, wire] = useState<[string, string]>(),
    [layers, count] = useState(2),
    [auto, route] = useState(true),
    [query, search] = useState(""),
    [hits, results] = useState<string[]>([]);
  const history = useRef<Drawing[]>([]),
    redo = useRef<Drawing[]>([]),
    drag = useRef<
      { start: Drawing; ref: string; x: number; y: number } | undefined
    >(undefined);
  const active = s.parts.find((p) => p.ref === selected);
  const all = s.parts.flatMap((p) =>
    p.pins.map((pin) => ({ p, pin, net: p.nets[pin[0]], point: pos(p, pin) })),
  );
  const nets = Array.from(new Set(all.map((a) => a.net).filter(Boolean)));
  const side = document.getElementById("sheetOptions");
  function write(next: Drawing) {
    set(next);
    wire(undefined);
    tell("");
    try {
      localStorage.setItem(storage, JSON.stringify(next));
    } catch {
      tell("Storage full. Save your project now.");
    }
  }
  function commit(next: Drawing, prev = s) {
    history.current = [...history.current.slice(-49), prev];
    redo.current = [];
    write(next);
  }
  function revise(diff: Partial<Item>) {
    commit({
      ...s,
      parts: s.parts.map((p) => (p === active ? { ...p, ...diff } : p)),
    });
  }
  function step(back = true) {
    const a = back ? history : redo,
      b = back ? redo : history;
    if (a.current.length) {
      b.current.push(s);
      write(a.current.pop()!);
    }
  }
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (e.target instanceof HTMLInputElement) return;
      if (e.key === "Escape") wire(undefined);
      if (e.ctrlKey && e.key.toLowerCase() === "z") {
        e.preventDefault();
        step(!e.shiftKey);
      }
      if (active && e.key.toLowerCase() === "r" && !e.ctrlKey)
        revise({ angle: (active.angle + 90) % 360 });
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  });
  useEffect(() => {
    if (!query) {
      results([]);
      return;
    }
    let alive = true;
    const t = setTimeout(
      () =>
        api({ action: "library", query })
          .then((d) => {
            if (alive) results(d.items.map((i: { id: string }) => i.id));
          })
          .catch((e) => tell(String(e))),
      350,
    );
    return () => {
      alive = false;
      clearTimeout(t);
    };
  }, [query]);
  async function job(fn: () => Promise<void>) {
    if (busy) return;
    wait(true);
    tell("");
    try {
      await fn();
    } catch (e) {
      tell(String(e));
    } finally {
      wait(false);
    }
  }
  async function symbol(key: string, fp: string) {
    const d = await api({ action: "symbol", key, fp });
    return { pins: d.pins as Pin[], fp: d.fp as string };
  }
  async function add(i: number, x?: number, y?: number, match?: string) {
    const [key, fp, prefix, value] = match
      ? [
          match,
          prompt("Exact KiCad footprint, or leave blank for library default") ||
            "",
          "U",
          match.split(":")[1],
        ]
      : palette[i];
    const n = s.parts.length;
    if (n >= 25) throw Error("Sheet limit is 25 parts");
    const p = {
      key,
      ref: fresh(s.parts, prefix),
      value,
      x: x ?? 150 + (n % 5) * 195,
      y: y ?? 140 + Math.floor(n / 5) * 135,
      angle: 0,
      mirror: false,
      nets: {},
      ...(await symbol(key, fp)),
    };
    commit({ ...s, parts: [...s.parts, p] });
    pick(p.ref);
  }
  async function template() {
    const parts: Item[] = [];
    for (const [i, ref, x, y, n1, n2] of [
      [2, "J1", 220, 340, "VCC", "GND"],
      [0, "R1", 510, 225, "VCC", "LED_A"],
      [1, "D1", 740, 390, "GND", "LED_A"],
    ] as const) {
      const [key, fp, , value] = palette[i];
      parts.push({
        key,
        ref,
        x,
        y,
        value,
        angle: i === 0 ? 90 : 0,
        mirror: false,
        nets: { 1: n1, 2: n2 },
        ...(await symbol(key, fp)),
      });
    }
    commit({ ...empty(), parts });
    pick("R1");
  }
  function connect(p: Item, num: string) {
    pick(p.ref);
    if (!first) {
      wire([p.ref, num]);
      return;
    }
    const [ref, n] = first;
    wire(undefined);
    if (ref === p.ref && n === num) return;
    const a = s.parts.find((t) => t.ref === ref)!.nets[n],
      b = p.nets[num];
    if (a && b && a !== b) {
      tell("Different nets. Disconnect or reassign a pin before joining.");
      return;
    }
    let index = 1;
    while (nets.includes("N" + index)) index++;
    const label = a || b || "N" + index;
    commit({
      ...s,
      parts: s.parts.map((t) => ({
        ...t,
        nets: {
          ...t.nets,
          ...(t.ref === ref ? { [n]: label } : {}),
          ...(t === p ? { [num]: label } : {}),
        },
      })),
    });
  }
  function changePin(p: Item, num: string, v: string | null) {
    if (v === null) return;
    if (v && !/^[\w+.\-]{1,32}$/.test(v)) {
      tell("Use short alphanumeric net names.");
      return;
    }
    const pins = { ...p.nets };
    if (v) pins[num] = v;
    else delete pins[num];
    commit({
      ...s,
      parts: s.parts.map((t) => (t === p ? { ...p, nets: pins } : t)),
    });
  }
  const [review, preview] = useState<{
    original: Drawing;
    before: string;
    sheet: Drawing;
    board: string;
    changes: string[];
    report: {
      violations: { description: string; severity: string }[];
      unconnected_items: unknown[];
    };
    issues: { description: string; severity: string }[];
  } | null>(null);
  async function compare(files?: File[], reviewTopology = false) {
    preview(null);
    let candidate = board,
      source: string | undefined;
    if (files) {
      const sch = files.find((f) => f.name.endsWith(".kicad_sch"));
      const pcb = files.find((f) => f.name.endsWith(".kicad_pcb"));
      if (!sch || !pcb || files.length !== 2 || sch.size + pcb.size > 4800000)
        throw Error(
          "Select one original Studio .kicad_sch and its .kicad_pcb, under 4.8 MB combined.",
        );
      source = await sch.text();
      candidate = await pcb.text();
    }
    const d = await api({
      action: "sync",
      board: candidate,
      source,
      sheet: s,
      reviewTopology,
    });
    preview({ ...d, original: s, before: board });
  }
  async function read(file: File) {
    if (file.size > 5000000) throw Error("Project exceeds 5 MB");
    const raw = await file.text();
    const data = file.name.endsWith(".kicad_sch")
      ? (await api({ action: "importSheet", source: raw })).sheet
      : JSON.parse(raw);
    const sheet = data.sheet || data;
    if (
      sheet.version !== 1 ||
      !Array.isArray(sheet.parts) ||
      sheet.parts.length > 25 ||
      !Number.isFinite(sheet.w) ||
      !Number.isFinite(sheet.h)
    )
      throw Error("Invalid project");
    const parts: Item[] = [];
    for (const p of sheet.parts) {
      if (
        ![0, 90, 180, 270].includes(p.angle) ||
        !Number.isFinite(p.x) ||
        !Number.isFinite(p.y) ||
        ![p.ref, p.value, p.key, p.fp, ...Object.values(p.nets)].every(
          (v) => typeof v === "string",
        )
      )
        throw Error("Invalid symbol");
      parts.push({ ...p, ...(await symbol(p.key, p.fp)) });
    }
    commit({ ...sheet, parts });
    pick("");
    if (data.board && typeof data.board === "string") restoreBoard(data.board);
  }
  async function check(download = false) {
    const d = await api({
      action: download ? "sheet" : "checkSheet",
      sheet: s,
    });
    tell(
      d.issues.length
        ? d.issues
            .map(
              (v: { severity: string; description: string }) =>
                v.severity + " · " + v.description,
            )
            .join(" | ")
        : "KiCad ERC · no findings. Netlist matched.",
    );
    if (download) {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([Uint8Array.from(atob(d.download), (c) => c.charCodeAt(0))]),
      );
      a.download = "schematic.zip";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    }
  }
  function local(svg: SVGSVGElement, x: number, y: number) {
    return new DOMPoint(x, y).matrixTransform(svg.getScreenCTM()!.inverse());
  }
  return (
    <div className="sheet">
      <div className="strip">
        <button onClick={() => commit(empty())}>New sheet</button>
        <button onClick={() => job(template)}>LED template</button>
        <button disabled={!history.current.length} onClick={() => step()}>
          Undo
        </button>
        <button disabled={!redo.current.length} onClick={() => step(false)}>
          Redo
        </button>
        <button
          onClick={() =>
            save("project.pcbstudio", JSON.stringify({ sheet: s, board }))
          }
        >
          Save project
        </button>
        <label title="Imports connectivity as a new flat copy. Keep the source.">
          Open copy
          <input
            type="file"
            hidden
            accept=".pcbstudio,.json,.kicad_sch"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) job(() => read(f));
              e.target.value = "";
            }}
          />
        </label>
      </div>
      <div className="strip">
        {palette.map(([k, , prefix], i) => (
          <button
            key={k}
            draggable
            onDragStart={(e) =>
              e.dataTransfer.setData("application/part", String(i))
            }
            onClick={() => job(() => add(i))}
          >
            ＋ {prefix === "J" ? "Header" : k.split(":")[1]}
          </button>
        ))}
      </div>
      <div className="paper">
        <svg
          style={{ width: zoom * 100 + "%", height: zoom * 100 + "%" }}
          viewBox="0 0 1100 780"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            const i = e.dataTransfer.getData("application/part");
            if (!i) return;
            e.preventDefault();
            e.stopPropagation();
            const point = local(e.currentTarget, e.clientX, e.clientY);
            job(() => add(+i, clamp(point.x, 1060), clamp(point.y, 740)));
          }}
          onPointerMove={(e) => {
            const d = drag.current;
            if (!d) return;
            const point = local(e.currentTarget, e.clientX, e.clientY);
            set({
              ...s,
              parts: s.parts.map((p) =>
                p.ref === d.ref
                  ? {
                      ...p,
                      x: clamp(point.x - d.x, 1060),
                      y: clamp(point.y - d.y, 740),
                    }
                  : p,
              ),
            });
          }}
          onPointerUp={() => {
            if (drag.current && s !== drag.current.start)
              commit(s, drag.current.start);
            drag.current = undefined;
          }}
          onPointerCancel={() => {
            if (drag.current) set(drag.current.start);
            drag.current = undefined;
          }}
        >
          {nets.map((n, i) => {
            const nodes = all.filter((a) => a.net === n);
            const [x, y] = nodes[0].point;
            const color = ["#5adebc", "#8fbdff", "#efc167", "#cb97f8"][i % 4];
            return (
              <g key={n} fill={color}>
                {nodes.slice(1).map(({ point: [u, v] }, j) => (
                  <path
                    key={j}
                    d={`M${x} ${y} H${(x + u) / 2} V${v} H${u}`}
                    stroke={color}
                    strokeWidth={2.5}
                    fill="none"
                  />
                ))}
                {nodes.length > 2 && <circle cx={x} cy={y} r={8} />}
                <text x={x + 12} y={y - 8} fontSize={16}>
                  {n}
                </text>
              </g>
            );
          })}
          {s.parts.map((p) => (
            <g
              key={p.ref}
              transform={`translate(${p.x} ${p.y})`}
              style={{ cursor: "move" }}
              onPointerDown={(e) => {
                pick(p.ref);
                const svg = e.currentTarget.ownerSVGElement!;
                svg.setPointerCapture(e.pointerId);
                const point = local(svg, e.clientX, e.clientY);
                drag.current = {
                  ref: p.ref,
                  start: s,
                  x: point.x - p.x,
                  y: point.y - p.y,
                };
              }}
            >
              <rect
                x="-40"
                y="-34"
                width="80"
                height="68"
                fill="transparent"
                stroke={selected === p.ref ? "#5adebc" : "none"}
                strokeDasharray="4 4"
              />
              <g
                transform={`scale(${p.mirror ? -1 : 1} 1) rotate(${-p.angle})`}
                stroke="#ffce85"
                strokeWidth={3}
                fill="none"
              >
                {glyph(p)}
              </g>
              <text y="-56" fill="white" textAnchor="middle" fontSize="19">
                {p.ref} · {p.value}
              </text>
            </g>
          ))}
          {all.map(({ p, pin, net, point: [x, y] }) => (
            <g
              key={p.ref + ":" + pin[0]}
              style={{ cursor: "crosshair" }}
              onClick={() => connect(p, pin[0])}
            >
              <title>
                {p.ref}.{pin[0]} {pin[1]} {net || "Open"}
              </title>
              <circle
                data-pin={p.ref + "." + pin[0]}
                cx={x}
                cy={y}
                r={8}
                strokeWidth="2.5"
                stroke={net ? "#62d3bd" : "#ff856a"}
                fill={
                  first?.[0] === p.ref && first[1] === pin[0]
                    ? "white"
                    : "#0b121c"
                }
              />
              <text
                pointerEvents="none"
                x={x - 17}
                y={y + 11}
                fontSize={14}
                fill="#b6c2d2"
              >
                {pin[0]}
              </text>
            </g>
          ))}
        </svg>
      </div>
      <div className="strip">
        {busy
          ? "Working…"
          : message ||
            (first
              ? "Pick another pin to connect · Esc cancels"
              : all.filter((a) => !a.net).length +
                " open pins · Connect pins by clicking two circles. Crossings do not join.")}
      </div>
      {side &&
        createPortal(
          <>
            <h3>Sheet · {s.parts.length} symbols</h3>
            <input
              placeholder="Search installed symbols"
              value={query}
              onChange={(e) => search(e.target.value)}
            />
            {query && (
              <div style={{ maxHeight: 140, overflow: "auto" }}>
                {hits.map((k) => (
                  <button
                    key={k}
                    onClick={() => job(() => add(0, undefined, undefined, k))}
                  >
                    {k}
                  </button>
                ))}
              </div>
            )}
            {active && (
              <article>
                <strong>{active.ref}</strong> {active.key}
                <p>{active.fp}</p>
                <button
                  onClick={() => {
                    const value = prompt("Value", active.value);
                    if (value) revise({ value });
                  }}
                >
                  Edit value · {active.value}
                </button>
                <button
                  onClick={() =>
                    job(async () => {
                      const fp = prompt("Library:Footprint", active.fp);
                      if (fp) revise(await symbol(active.key, fp));
                    })
                  }
                >
                  Assign footprint
                </button>
                <div className="strip">
                  <button
                    onClick={() => revise({ angle: (active.angle + 90) % 360 })}
                  >
                    Rotate
                  </button>
                  <button onClick={() => revise({ mirror: !active.mirror })}>
                    Mirror
                  </button>
                  <button
                    onClick={() => {
                      const ref = fresh(
                        s.parts,
                        active.ref.replace(/\d+$/, ""),
                      );
                      commit({
                        ...s,
                        parts: [
                          ...s.parts,
                          {
                            ...active,
                            ref,
                            nets: {},
                            x: clamp(active.x + 120, 1060),
                          },
                        ],
                      });
                      pick(ref);
                    }}
                  >
                    Duplicate
                  </button>
                  <button
                    onClick={() =>
                      commit({
                        ...s,
                        parts: s.parts.filter((p) => p !== active),
                      })
                    }
                  >
                    Delete
                  </button>
                </div>
                {active.pins.map(([n, label]) => (
                  <button
                    key={n}
                    onClick={() =>
                      changePin(
                        active,
                        n,
                        prompt(
                          "Net name, VCC or GND. Clear to disconnect.",
                          active.nets[n],
                        ),
                      )
                    }
                  >
                    {n} {label} · {active.nets[n] || "Open"}
                  </button>
                ))}
              </article>
            )}
            <button onClick={() => job(() => check())}>
              Check sheet · ERC
            </button>
            <button onClick={() => job(() => check(true))}>
              ↓ Schematic, PDF & nets
            </button>
            <h3>Linked layout</h3>
            <p>
              Update values and whole net names on an existing Studio board. For
              native edits, save both files after F8 and select them together.
              Basic retains its own drawing positions. Native graphics and
              project rules stay in the original files.
            </p>
            <button
              disabled={busy || !board || !s.parts.length}
              onClick={() => job(() => compare())}
            >
              Review PCB update
            </button>
            <button
              disabled={busy || !board || !s.parts.length}
              onClick={() => job(() => compare(undefined, true))}
            >
              Preview pin changes and affected copper
            </button>
            <p>
              Pin changes keep placement and unrelated routes. Applying clears
              tracks and vias on changed nets. Reroute and check all open
              connections. Boards with zones or affected locked tracks require
              native editing.
            </p>
            <label>
              Compare native pair
              <input
                type="file"
                disabled={busy || !s.parts.length}
                multiple
                accept=".kicad_sch,.kicad_pcb"
                onChange={(e) => {
                  const files = Array.from(e.target.files || []);
                  e.target.value = "";
                  if (files.length) job(() => compare(files));
                }}
              />
            </label>
            {review && review.original === s && review.before === board && (
              <article>
                <h3>KiCad parity passed</h3>
                {review.changes.length === 0 ? (
                  <p>Values and nets match. The incoming layout may differ.</p>
                ) : (
                  review.changes.map((line, i) => <p key={i}>{line}</p>)
                )}
                <p>
                  ERC {review.issues.length} · DRC{" "}
                  {review.report.violations.length} · open{" "}
                  {review.report.unconnected_items.length}
                </p>
                {[...review.issues, ...review.report.violations].map((v, i) => (
                  <p key={i}>
                    {v.severity} · {v.description}
                  </p>
                ))}
                <button
                  disabled={
                    busy ||
                    review.report.violations.some((v) => v.severity === "error")
                  }
                  onClick={() => {
                    try {
                      localStorage.setItem(
                        "studio.pre-sync",
                        JSON.stringify({ sheet: s, board }),
                      );
                      commit(review.sheet);
                      restoreBoard(review.board);
                      preview(null);
                      tell("Applied. Previous project saved in this profile.");
                    } catch {
                      tell(
                        "Unable to store backup. Save externally and free space first.",
                      );
                    }
                  }}
                >
                  Back up and apply
                </button>
                <button onClick={() => preview(null)}>
                  Discard comparison
                </button>
              </article>
            )}
            {localStorage.getItem("studio.pre-sync") && (
              <button
                onClick={() =>
                  save(
                    "before-sync.pcbstudio",
                    localStorage.getItem("studio.pre-sync")!,
                  )
                }
              >
                Export previous project
              </button>
            )}
            <h3>Generate a new PCB</h3>
            <div className="strip">
              {(["w", "h"] as const).map((k) => (
                <label key={k}>
                  {k} mm
                  <input
                    type="number"
                    min={10}
                    max={k === "w" ? 300 : 250}
                    value={s[k]}
                    onChange={(e) => commit({ ...s, [k]: +e.target.value })}
                  />
                </label>
              ))}
            </div>
            <select
              value={layers}
              onChange={(e) => count(+e.target.value)}
              disabled={!auto}
            >
              {[1, 2, 4, 6, 8].map((n) => (
                <option key={n} value={n}>
                  {n === 1 ? "Front only" : n + " layers"}
                </option>
              ))}
            </select>
            <label>
              <input
                style={{ width: 18 }}
                type="checkbox"
                checked={auto}
                onChange={(e) => route(e.target.checked)}
              />
              Route after placement
            </label>
            <button
              disabled={busy || !s.parts.length}
              className="primary"
              onClick={() => generate(s, layers, auto)}
            >
              Generate PCB
            </button>
            <p>
              Replaces the working board. Save first. Export preserves
              connectivity with KiCad labels. Graphic wire paths are local.
            </p>
          </>,
          side,
        )}
    </div>
  );
}
