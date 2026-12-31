import { Desk, Home, Robotics } from "./Desk";
import { Drill } from "./Drill";
import { Firmware } from "./Firmware";
import { Designer } from "./DesignTools";
import { Professional } from "./Professional";
import { Sheet, draft } from "./Sheet";
import { Projects, Materials } from "./Projects";
import { Lab } from "./Lab";
import { Library } from "./Library";
import { native, request } from "./bridge";
import React, { useEffect, useState as state } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
type Point = [number, number];
type Part = {
  silk: string;
  ref: string;
  value: string;
  at: Point;
  angle: number;
  name: string;
  locked: boolean;
  pads: {
    at: Point;
    size: Point;
    num: string;
    net: string;
    hole: number;
    layer: string;
    angle: number;
  }[];
};
type Issue = {
  description: string;
  severity: string;
  items: { pos: { x: number; y: number }; description: string }[];
};
type Board = {
  zones: { layer: string; rule: boolean; box: number[] }[];
  thickness: number;
  board: string;
  box: number[];
  layers: string[];
  parts: Part[];
  tracks: {
    a: Point;
    z: Point;
    width: number;
    hole: number;
    net: string;
    layer: string;
  }[];
  report: { unconnected_items: Issue[]; violations: Issue[] };
};
function save(name: string, data: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data]));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
const studies: Record<string, string> = {
  fanout: "Unrouted DATA pair",
  monitor: "Battery monitor",
  flasher: "555 LED flasher",
  regulator: "5 V regulator",
  driver: "Relay coil driver",
  breakout: "ATtiny85 breakout",
  stereo: "Stereo MEMS carrier",
};
function App() {
  const [chosen, selectPart] = state({ key: "", override: "" });
  const [b, set] = state<Board>(),
    [sel, pick] = state(""),
    [busy, status] = state(""),
    [err, error] = state(""),
    [light, theme] = state(localStorage.getItem("theme") === "light"),
    [zoom, scale] = state(1),
    [hidden, hide] = state<string[]>([]),
    [filter, search] = state(""),
    [tab, open] = state("Inspect"),
    [name, title] = state("Signal bridge"),
    [pan, move] = state<Point>([0, 0]);
  const [last, before] = state<number>();
  const ctrl = React.useRef<AbortController | null>(null);
  const [op, tool] = state("select"),
    [kind, choose] = state("Resistor"),
    [net, label] = state("GND"),
    [side, flip] = state("F.Cu"),
    [width, size] = state(0.4),
    [grid, snap] = state(0.5),
    [start, begin] = state<Point>(),
    [measure, read] = state("");
  const past = React.useRef<string[]>([]),
    future = React.useRef<string[]>([]);
  function rewind(reverse = false) {
    const src = reverse ? future : past,
      dst = reverse ? past : future;
    if (!b || busy || !src.current.length) return;
    dst.current.push(b.board);
    load(src.current.pop()!, "inspect", { history: true });
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (tab === "Sheet") return;
      if (
        e.ctrlKey &&
        e.key === "z" &&
        !(e.target instanceof HTMLInputElement)
      ) {
        e.preventDefault();
        rewind(e.shiftKey);
      }
      if (e.key === "Escape") {
        tool("select");
        begin(undefined);
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  function edit(op: string, fields = {}) {
    if (b && !busy) load(b.board, "edit", { op, ref: sel, ...fields });
  }
  function act(at: Point) {
    if (op === "library") {
      const ref = prompt("Unique reference");
      if (ref) edit("library", { ...chosen, ref, at });
    }
    if (op === "add") {
      const ref = prompt("Unique reference");
      if (ref) edit(op, { at, kind, ref, value: kind });
    }
    if (op === "move") edit(op, { at });
    if (op === "via") edit(op, { at, net });
    if (["track", "plane", "keepout", "measure"].includes(op)) {
      if (start) {
        if (op !== "measure")
          edit(op, { net, side, width, at: start, end: at });
        else
          read(
            Math.hypot(start[0] - at[0], start[1] - at[1]).toFixed(3) + " mm",
          );
      }
      begin(start && op !== "track" ? undefined : at);
    }
  }
  const pins =
    b?.parts.flatMap((p) =>
      p.pads.map((a) => ({ ref: p.ref, pin: a.num, net: a.net })),
    ) || [];
  async function load(board: string, action = "inspect", options = {}) {
    if (ctrl.current) return;
    status(action);
    error("");
    const c = new AbortController();
    ctrl.current = c;
    try {
      const r = await request({ board, action, ...options }, c.signal);
      const d = await r.json();
      if (!r.ok || d.error)
        throw Error(d.error || d.detail || "Request failed");
      if (d.download) {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(
          new Blob([Uint8Array.from(atob(d.download), (v) => v.charCodeAt(0))]),
        );
        a.download =
          action === "assembly"
            ? "assembly.zip"
            : action === "exchange"
              ? "exchange.zip"
              : action === "package"
                ? "fabrication.zip"
                : action === "schematic"
                  ? "circuit.zip"
                  : "artwork.pdf";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
        return;
      }
      if (b && b.board !== d.board && !("history" in options)) {
        past.current = [...past.current.slice(-14), b.board];
        future.current = [];
      }
      set(d);
      if (action === "generate") {
        title("Generated board");
        open("Inspect");
        scale(1);
        move([0, 0]);
        before(undefined);
      }
      try {
        localStorage.setItem("pcb.v1", d.board);
      } catch {
        error("Local recovery storage full. Save PCB.");
      }
    } catch (e) {
      error(String(e));
    } finally {
      ctrl.current = null;
      status("");
    }
  }
  useEffect(() => {
    const saved = localStorage.getItem("pcb.v1");
    if (saved) {
      title("Recovered board");
      load(saved);
      return;
    }
    fetch("/examples/bridge.kicad_pcb")
      .then((r) => r.text())
      .then((s) => load(s));
  }, []);
  const [x, y, w, h] = b?.box || [0, 0, 40, 25],
    f = b?.parts.find((p) => p.ref === sel),
    issues = b ? [...b.report.violations, ...b.report.unconnected_items] : [];
  const [left, setLeft] = state(214),
    [right, setRight] = state(284),
    [consoleOpen, showLog] = state(false);
  const cursor = React.useRef<HTMLSpanElement>(null);
  function go(id: string) {
    if (id === "Import")
      return document
        .querySelector<HTMLInputElement>('header input[type="file"]')
        ?.click();
    if (id === "Save") {
      if (b) save("studio.kicad_pcb", b.board);
      return;
    }
    if (id === "Professional")
      return document
        .querySelector<HTMLButtonElement>("header button")
        ?.click();
    if (id === "Left") return setLeft(left ? 0 : 214);
    if (id === "Right") return setRight(right ? 0 : 284);
    open(id);
    tool("select");
    begin(undefined);
    if (!right) setRight(284);
  }
  function grip(start: boolean) {
    return (
      <div
        className={"grip " + (start ? "west" : "east")}
        role="separator"
        aria-label={start ? "Projects width" : "Inspector width"}
        onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
        onPointerMove={(e) => {
          if (e.currentTarget.hasPointerCapture(e.pointerId)) {
            if (start) setLeft(Math.max(175, Math.min(320, e.clientX)));
            else
              setRight(
                Math.max(225, Math.min(390, window.innerWidth - e.clientX)),
              );
          }
        }}
      />
    );
  }
  const color = (l: string) =>
    l === "F.Cu" ? "#ff8062" : l === "B.Cu" ? "#56abff" : "#b596ff";
  return (
    <main
      style={{ gridTemplateColumns: left + "px minmax(0,1fr) " + right + "px" }}
      onDragOver={(e) => e.preventDefault()}
      onDrop={async (e) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file?.name.endsWith(".kicad_pcb") && file.size < 5000000) {
          title(file.name);
          load(await file.text());
          scale(1);
          move([0, 0]);
        } else error("Drop a KiCad board under 5 MB");
      }}
      className={light ? "light" : ""}
    >
      <Desk go={go} />
      <header>
        <strong title="MIT · Engineering preview">◈　PCB Studio</strong>
        <Professional board={b?.board} busy={!!busy} />
        {native && (
          <button
            onClick={async () => {
              if (
                !confirm(
                  "Check GitHub for public release information? Only a request for release metadata will be sent. Updates are manual.",
                )
              )
                return;
              try {
                const data = await (
                  await request({ action: "updates" })
                ).json();
                alert(
                  "Installed preview 0.3.0 · Manual updates only\nGitHub metadata is informational. Verify packages independently.\n" +
                    (data.message || data.error),
                );
              } catch {
                alert(
                  "Update check unavailable. The local app remains usable.",
                );
              }
            }}
          >
            Check for updates
          </button>
        )}
        <span>{name}</span>
        <i />
        <button
          onClick={() => {
            localStorage.setItem("theme", light ? "dark" : "light");
            theme(!light);
          }}
        >
          ◐ Theme
        </button>
        <label>
          Import PCB
          <input
            hidden
            type="file"
            accept=".kicad_pcb"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (file && file.size < 5000000) {
                title(file.name);
                load(await file.text());
                scale(1);
                move([0, 0]);
              } else error("Select a PCB under 5 MB");
            }}
          />
        </label>
        <button
          className="primary"
          disabled={!b}
          onClick={() => save("studio.kicad_pcb", b!.board)}
        >
          ↓ Save PCB
        </button>
      </header>
      <aside hidden={!left} className="projects">
        <h3>Workspace</h3>
        <div className="switcher">
          {[
            "Home",
            "AI Designer",
            "Firmware Lab",
            "Robotics",
            "Digital Logic",
            "CNC Milling",
          ].map((s, i) => (
            <button
              className={s === tab ? "active" : ""}
              key={s}
              onClick={() => go(s)}
            >
              <span aria-hidden="true">
                {["⌂", "✧", "▣", "⚙", "⊞", "◎"][i]}
              </span>
              {s}
            </button>
          ))}
        </div>
        <h3>Projects</h3>
        {b && (
          <Projects
            b={b}
            name={name}
            restore={(r) => {
              title(r.name);
              load(r.board);
            }}
          />
        )}
        <button
          onClick={() => {
            const w = prompt("Width mm", "60"),
              h = prompt("Height mm", "40");
            if (w && h) {
              title("Untitled");
              load("", "new", { w, h });
            }
          }}
        >
          ＋ Blank board
        </button>
        {["indicator", "bridge"].map((k) => (
          <button
            key={k}
            onClick={async () => {
              title(k);
              open("Inspect");
              before(undefined);
              load(await (await fetch("/examples/" + k + ".kicad_pcb")).text());
            }}
          >
            {k === "indicator" ? "LED indicator" : "Signal bridge"}
          </button>
        ))}
        <select
          aria-label="More example boards"
          value=""
          onChange={async (e) => {
            const k = e.target.value;
            if (k in studies) {
              title(studies[k]);
              open("Inspect");
              before(undefined);
              load(await (await fetch("/examples/" + k + ".kicad_pcb")).text());
            }
          }}
        >
          <option value="">More examples…</option>
          {Object.entries(studies).map(([k, v]) => (
            <option value={k} key={k}>
              {v}
            </option>
          ))}
        </select>
        <button disabled={!past.current.length} onClick={() => rewind()}>
          ↶ Undo
        </button>
        <button disabled={!future.current.length} onClick={() => rewind(true)}>
          ↷ Redo
        </button>
        <p>
          Approximate view · verify geometry in KiCad. Save a backup before
          editing.
        </p>
        <h3>Copper layers</h3>
        {b?.layers.map((l) => (
          <button
            key={l}
            onClick={() =>
              hide(
                hidden.includes(l)
                  ? hidden.filter((i) => i !== l)
                  : [...hidden, l],
              )
            }
          >
            <span style={{ color: color(l) }}>■</span> {l}
            <i />
            {hidden.includes(l) ? "Hidden" : "Visible"}
          </button>
        ))}
        <h3>Components · {b?.parts.length}</h3>
        <input
          placeholder="Find reference or value"
          value={filter}
          onChange={(e) => search(e.target.value)}
        />
        {b?.parts
          .filter((p) =>
            (p.ref + p.value).toLowerCase().includes(filter.toLowerCase()),
          )
          .map((p, i) => (
            <button
              key={i}
              className={p === f ? "active" : ""}
              onClick={() => pick(p.ref)}
            >
              {p.ref}
              <i />
              {p.value}
            </button>
          ))}
      </aside>
      <section>
        {grip(true)}
        {grip(false)}
        <nav>
          {[
            "Sheet",
            "Inspect",
            "Library",
            "Circuit",
            "Edit",
            "Route",
            "Print",
            "3D",
            "Lab",
            "BOM",
            "Calc",
          ].map((t) => (
            <button
              className={tab === t ? "active" : ""}
              key={t}
              onClick={() => {
                open(t);
                tool("select");
                begin(undefined);
              }}
            >
              {t}
            </button>
          ))}
          <i />
          <button onClick={() => scale(zoom * 0.8)}>−</button>
          {Math.round(zoom * 100)}%
          <button onClick={() => scale(zoom * 1.25)}>+</button>
          <button
            onClick={() => {
              scale(1);
              move([0, 0]);
            }}
          >
            Fit
          </button>
        </nav>
        {tab === "Home" ? (
          <Home go={go} />
        ) : tab === "Robotics" ? (
          <Robotics go={go} />
        ) : tab === "Firmware Lab" ? (
          <Firmware />
        ) : tab === "Digital Logic" || tab === "AI Designer" ? (
          <Designer
            key={tab}
            logic={tab === "Digital Logic"}
            open={() => go("Sheet")}
          />
        ) : tab === "CNC Milling" && b ? (
          <Drill key={b.board} board={b.board} save={save} />
        ) : tab === "Sheet" ? (
          <Sheet
            selected={sel}
            pick={pick}
            save={save}
            board={b?.board || ""}
            zoom={zoom}
            restoreBoard={(raw) => load(raw)}
            generate={(sheet, count, auto) =>
              load("", "generate", { sheet, count, auto })
            }
          />
        ) : tab === "BOM" && b ? (
          <Materials b={b} save={save} />
        ) : tab === "Lab" && b ? (
          <Lab
            key={b.board.length}
            board={b.board}
            nets={pins.map((p) => p.net)}
            save={save}
          />
        ) : tab === "Circuit" && b ? (
          <Diagram b={b} wire={(pair, net) => edit("wire", { pair, net })} />
        ) : tab === "3D" && b ? (
          <Preview b={b} key={b.board} />
        ) : (
          <svg
            onClick={(e) => {
              if (tab === "Edit" && grid > 0) {
                const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(
                  e.currentTarget.getScreenCTM()!.inverse(),
                );
                act([
                  Math.round(p.x / grid) * grid,
                  Math.round(p.y / grid) * grid,
                ]);
              }
            }}
            viewBox={[
              x + w / 2 - (w * 0.7) / zoom + pan[0],
              y + h / 2 - (h * 0.7) / zoom + pan[1],
              (w * 1.4) / zoom,
              (h * 1.4) / zoom,
            ].join(" ")}
            onWheel={(e) =>
              scale(
                Math.min(12, Math.max(0.4, zoom * (e.deltaY > 0 ? 0.9 : 1.1))),
              )
            }
            onPointerDown={(e) =>
              e.currentTarget.setPointerCapture(e.pointerId)
            }
            onPointerMove={(e) => {
              const matrix = e.currentTarget.getScreenCTM();
              if (matrix && cursor.current) {
                const m = new DOMPoint(e.clientX, e.clientY).matrixTransform(
                  matrix.inverse(),
                );
                cursor.current.textContent =
                  m.x.toFixed(2) + "  /  " + m.y.toFixed(2) + " mm";
              }
              if (e.buttons && op === "select") {
                const k = e.currentTarget.getScreenCTM()!.a;
                move([pan[0] - e.movementX / k, pan[1] - e.movementY / k]);
              }
            }}
          >
            <rect
              x={x}
              y={y}
              width={w}
              height={h}
              fill="#103c38"
              stroke="#77b9a2"
              strokeWidth=".08"
            />
            {b?.zones.map(({ box: [a, c, w, h], rule, layer }, i) =>
              hidden.includes(layer) ? null : (
                <rect
                  key={i}
                  x={a}
                  y={c}
                  width={w}
                  height={h}
                  stroke={rule ? "red" : color(layer)}
                  strokeWidth=".1"
                  fill={rule ? "red" : color(layer)}
                  fillOpacity=".2"
                />
              ),
            )}
            {b?.tracks.map((t, i) =>
              hidden.includes(t.layer) ? null : (
                <line
                  key={i}
                  x1={t.a[0]}
                  y1={t.a[1]}
                  x2={t.z[0]}
                  y2={t.z[1]}
                  stroke={color(t.layer)}
                  strokeWidth={t.width}
                  strokeLinecap="round"
                />
              ),
            )}
            {b?.report.unconnected_items.map(
              ({ items: [a, z] }, i) =>
                z && (
                  <line
                    key={i}
                    x1={a.pos.x}
                    y1={a.pos.y}
                    x2={z.pos.x}
                    y2={z.pos.y}
                    stroke="#88dcec"
                    strokeWidth=".08"
                    strokeDasharray=".4 .25"
                  />
                ),
            )}
            {b?.parts.map((p, i) => (
              <g
                key={i}
                onPointerDown={() => pick(p.ref)}
                style={{ cursor: "pointer" }}
              >
                <path
                  d={p.silk}
                  stroke={p === f ? "#79ffe4" : "#b2d7ca"}
                  fill="none"
                  strokeWidth=".12"
                />
                {p.pads.map(
                  ({ at: [a, c], size: [u, v], hole, angle, net, layer }, j) =>
                    hidden.includes(layer) ? null : (
                      <g
                        key={j}
                        transform={`translate(${a} ${c}) rotate(${-angle})`}
                      >
                        <title>
                          {p.ref} · {net}
                        </title>
                        <rect
                          x={-u / 2}
                          y={-v / 2}
                          width={u}
                          height={v}
                          rx={hole ? u / 2 : 0.15}
                          fill={f === p ? "white" : "#efbf70"}
                        />
                        <circle r={hole / 2} fill="#101822" />
                      </g>
                    ),
                )}
                <text
                  x={p.at[0]}
                  y={p.at[1] - 3.8}
                  fontSize="1"
                  textAnchor="middle"
                  fill={p === f ? "#60ffdd" : "#fff"}
                >
                  {p.ref}
                </text>
              </g>
            ))}
            {issues
              .flatMap((v) => v.items.map((a) => a.pos))
              .map(
                (a, i) =>
                  a && (
                    <circle
                      key={i}
                      cx={a.x}
                      cy={a.y}
                      r="1"
                      stroke="#ff765a"
                      strokeWidth=".09"
                      fill="none"
                      pointerEvents="none"
                    />
                  ),
              )}
          </svg>
        )}
        {busy && (
          <button className="busy" onClick={() => ctrl.current?.abort()}>
            {busy} … Cancel
          </button>
        )}
        {err && (
          <button className="error" onClick={() => error("")}>
            {err} ×
          </button>
        )}
        {consoleOpen && (
          <div className="diagnostics">
            <button onClick={() => showLog(false)}>Close</button>
            <h3>Board diagnostics · {name}</h3>
            <p>
              {busy || "Idle"} {err}
            </p>
            {issues.length ? (
              issues.map((v, i) => (
                <p key={i}>
                  {v.severity} · {v.description}
                </p>
              ))
            ) : (
              <p>{b ? "No board findings in the last check" : "No results"}</p>
            )}
          </div>
        )}
        <footer>
          <button onClick={() => showLog(!consoleOpen)}>
            Console · {issues.length}
          </button>
          <span ref={cursor} />
          <span>
            {side} · grid {grid} mm
          </span>
          {w.toFixed(2)} × {h.toFixed(2)} mm
          <i />
          {new Set(pins.map((a) => a.net).filter(Boolean)).size} nets ·{" "}
          {b?.tracks.length} tracks & vias · {b?.layers.length} layers
        </footer>
      </section>
      <aside hidden={!right}>
        {tab === "3D" && b && (
          <>
            <button onClick={() => load(b.board, "assembly")}>
              ↓ KiCad assembly STEP + PNG
            </button>
            <p>
              19 local models · includes S3, SOT-23-5, headers and passives.
              Verify fit before fabrication.
            </p>
          </>
        )}
        <div id="sheetOptions" />
        {tab === "Library" && (
          <Library
            place={(key, override) => {
              selectPart({ key, override });
              open("Edit");
              tool("library");
            }}
          />
        )}
        {tab === "Calc" && <Calc />}
        {tab === "Edit" && (
          <>
            <h3>Layout · mm</h3>
            {op === "library" && (
              <p>Click board to place {chosen.key}. Esc to stop.</p>
            )}
            <select
              value={op}
              onChange={(e) => {
                tool(e.target.value);
                begin(undefined);
              }}
            >
              {[
                "select",
                ...(op === "library" ? ["library"] : []),
                "add",
                "move",
                "track",
                "via",
                "plane",
                "keepout",
                "measure",
              ].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
            {op === "add" && (
              <select value={kind} onChange={(e) => choose(e.target.value)}>
                {[
                  "Resistor",
                  "Capacitor",
                  "LED",
                  "Diode",
                  "Inductor",
                  "Header",
                  "Switch",
                  "TO92",
                  "DIP8",
                ].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            )}
            Grid
            <input
              type="number"
              min=".1"
              step=".1"
              value={grid}
              onChange={(e) => snap(+e.target.value)}
            />
            {["track", "via", "plane", "keepout"].includes(op) && (
              <>
                Net
                <input value={net} onChange={(e) => label(e.target.value)} />
                <select onChange={(e) => flip(e.target.value)}>
                  <option>F.Cu</option>
                  <option>B.Cu</option>
                </select>
                Trace width
                <input
                  type="number"
                  value={width}
                  step=".05"
                  onChange={(e) => size(+e.target.value)}
                />
              </>
            )}
            <p>
              Click canvas to apply · Esc to stop. {start?.join(", ")} {measure}
            </p>
            <button onClick={() => edit("place")}>Auto place unlocked</button>
            {f && (
              <>
                <button onClick={() => edit("rotate")}>Rotate {sel} 90°</button>
                <button onClick={() => edit("lock")}>
                  {f.locked ? "Unlock" : "Lock"} {sel}
                </button>
                <button
                  onClick={() => {
                    const value = prompt("Value", f.value);
                    if (value) edit("value", { value });
                  }}
                >
                  Change value
                </button>
              </>
            )}
          </>
        )}
        {tab === "Circuit" && (
          <>
            <button onClick={() => load(b!.board, "schematic")}>
              ↓ KiCad schematic + ERC
            </button>
            <p>
              Curated two-pin parts only. Verify polarity and values. Symbols
              inferred from footprint.
            </p>
            <h3>Physical pin netlist</h3>
            <p>
              Select a component. Assign matching labels to connect pins,
              including GND or VCC. Check device pinouts separately.
            </p>
            {f?.pads.map((a, i) => (
              <button
                key={i}
                onClick={() => {
                  const net = prompt("Net name", a.net || "GND");
                  if (net) edit("pin", { pin: a.num, net });
                }}
              >
                {sel}.{a.num} → {a.net || "Assign"}
              </button>
            ))}
            <button
              onClick={() => save("nets.json", JSON.stringify(pins, null, 2))}
            >
              ↓ Netlist
            </button>
            {Array.from(new Set(pins.map((a) => a.net))).map((n) => (
              <article key={n}>
                {n || "Unassigned"}
                <p>
                  {pins
                    .filter((a) => a.net === n)
                    .map((a) => a.ref + "." + a.pin)
                    .join(" — ")}
                </p>
              </article>
            ))}
          </>
        )}
        {tab === "Print" && b && (
          <>
            <button onClick={() => load(b.board, "exchange")}>
              ↓ STEP body · IPC-2581 · ODB++ · SVG
            </button>
            <button onClick={() => load(b.board, "package")}>
              ↓ Fabrication ZIP
            </button>
            <button
              onClick={() => load(b.board, "package", { sheet: draft() })}
            >
              ↓ Linked sheet + fabrication ZIP
            </button>
            <h3>DIY · actual size</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                load(
                  b.board,
                  "pdf",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
              }}
            >
              <select name="layer">
                {["F.Cu", "B.Cu", "drill", "F.Silkscreen"].map((l) => (
                  <option key={l}>{l}</option>
                ))}
              </select>
              <select name="paper">
                <option>A4</option>
                <option>A3</option>
                <option>Letter</option>
              </select>
              Copies
              <input
                type="number"
                min="1"
                max="64"
                defaultValue="1"
                name="copies"
              />
              {["mirror", "centres", "outline", "negative", "landscape"].map(
                (k) => (
                  <label key={k}>
                    <input style={{ width: 16 }} type="checkbox" name={k} />
                    {k}
                  </label>
                ),
              )}
              <button className="primary">↓ Print PDF</button>
            </form>
            <b>
              {issues.length ? "Unresolved findings. Proof only. " : ""}Print at
              100%. Check the ruler.
            </b>
            <p>
              Double-sided vias need manual connections. Avoid multilayer
              fabrication at home.
            </p>
          </>
        )}
        {tab === "Route" && b && (
          <>
            <h3>Freerouting · local</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                before(b.report.unconnected_items.length);
                load(
                  b.board,
                  "route",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
              }}
            >
              <select name="count" defaultValue={b.layers.length}>
                {[1, 2, 4, 6, 8].map((n) => (
                  <option key={n} value={n}>
                    {n === 1 ? "Front only · no vias" : n + " copper layers"}
                  </option>
                ))}
              </select>
              {Object.entries({
                width: Object.values(studies).includes(name) ? 0.25 : 0.4,
                gap: Object.values(studies).includes(name) ? 0.2 : 0.3,
                via: 0.8,
                hole: 0.4,
              }).map(([k, v]) => (
                <div key={k}>
                  {k} (mm)
                  <input
                    type="number"
                    step=".05"
                    name={k}
                    defaultValue={v}
                    required
                  />
                </div>
              ))}
              <button disabled={!!busy} className="primary">
                Route board
              </button>
            </form>
            <p>
              Default class only. Save a copy first. Single-sided keeps KiCad’s
              two-layer container.
            </p>
            {last != null && (
              <p>
                Open connections {last} → {b.report.unconnected_items.length}.{" "}
                {b.report.unconnected_items.length > 0
                  ? "Consider insulated jumpers at dashed links."
                  : ""}
              </p>
            )}
          </>
        )}
        {tab !== "Sheet" && (
          <>
            {" "}
            <h3>{f ? f.ref + " · " + f.value : "Board inspection"}</h3>
            {f && (
              <article>
                {f.name}
                <p>
                  {f.at.join(", ")} mm · {f.angle}°
                </p>
                {f.pads.map((a, i) => (
                  <p key={i}>
                    Pin {a.num}　{a.net || "—"} · Ø {a.hole}
                  </p>
                ))}
              </article>
            )}
            <button onClick={() => b && load(b.board)}>Run KiCad DRC</button>
            {tab === "Inspect" && b && (
              <PairRules
                key={b.board}
                board={b.board}
                apply={(next) => load(next)}
              />
            )}
            <h3>Findings · {issues.length}</h3>
            {issues.map((v, i) => (
              <article key={i}>
                <b>
                  {v.severity} · {v.description}
                </b>
                {v.items.map((a, j) => (
                  <p key={j}>{a.description}</p>
                ))}
              </article>
            ))}
            <button
              onClick={() =>
                save("drc.json", JSON.stringify(b?.report, null, 2))
              }
            >
              ↓ Download report
            </button>
            <p>
              Board-only checks use KiCad defaults. Review electrical intent and
              fabrication limits separately.
            </p>
          </>
        )}{" "}
      </aside>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
function Calc() {
  const [v, update] = state<Record<string, number>>({
    "Supply V": 5,
    "LED Vf": 2,
    "Current A": 0.01,
    "R1 Ω": 470,
    "R2 Ω": 1000,
    "Length mm": 100,
    "Width mm": 0.4,
    "Copper µm": 35,
    "Rise °C": 10,
    "Drill mm": 0.4,
    "Ring mm": 0.2,
    "C µF": 1,
    "Thermal resistance K/W": 50,
    "C2 µF": 2,
    "L mH": 10,
    "Capacity mAh": 1000,
    "Frequency Hz": 1000,
    "High time µs": 500,
  });
  const [
    s,
    f,
    i,
    a,
    b,
    l,
    w,
    t,
    dt,
    d,
    r,
    cap,
    theta,
    c2,
    ind,
    capacity,
    freq,
    high,
  ] = Object.values(v);
  const R = (0.01724 * l) / (w * t);
  return (
    <>
      <h3>Engineering estimates</h3>
      {Object.entries(v).map(([k, n]) => (
        <div key={k}>
          {k}
          <input
            type="number"
            step="any"
            value={n}
            onChange={(e) => update({ ...v, [k]: +e.target.value })}
          />
        </div>
      ))}
      {Object.values(v).some((n) => n <= 0)
        ? "All inputs must be positive"
        : Object.entries({
            "Ohm · V/R1 (A)": s / a,
            "LED series Ω": (s - f) / i,
            "Divider V": (s * b) / (a + b),
            "Series Ω": a + b,
            "Parallel Ω": (a * b) / (a + b),
            "R1 power W": (s * s) / a,
            "RC time ms": (a * cap) / 1000,
            "Parallel C µF": cap + c2,
            "Series C µF": (cap * c2) / (cap + c2),
            "RC cutoff Hz": 1e6 / (2 * Math.PI * a * cap),
            "RL cutoff Hz": (1000 * a) / (2 * Math.PI * ind),
            "555 astable Hz": 1.44e6 / ((a + 2 * b) * cap),
            "Ideal runtime h": capacity / (i * 1000),
            "Vacuum wavelength m": 299792458 / freq,
            "Duty cycle %": high * freq <= 1e6 ? (high * freq) / 10000 : NaN,
            "Stored energy µJ": 0.5 * cap * s * s,
            "R1 rise K": (theta * s * s) / a,
            "Copper Ω": R,
            "Drop V": R * i,
            "IPC-2221 external A":
              0.048 * dt ** 0.44 * ((w * t * 1000) / 25.4 ** 2) ** 0.725,
            "Via pad Ø mm": d + 2 * r,
          }).map(([k, n]) => (
            <p key={k}>
              {k}　<strong>{n > 0 ? n.toPrecision(4) : "Check input"}</strong>
            </p>
          ))}
      <p>20 °C copper, unloaded divider. Estimates only.</p>
    </>
  );
}
function Preview({ b }: { b: Board }) {
  const el = React.useRef<HTMLDivElement>(null);
  const [asset, show] = state<ArrayBuffer>(),
    [loading, start] = state(false),
    [message, report] = state("");
  const job = React.useRef<AbortController | null>(null);
  useEffect(() => () => job.current?.abort(), []);
  async function assemble() {
    if (asset) {
      show(undefined);
      report("");
      return;
    }
    if (job.current) {
      job.current.abort();
      return;
    }
    const c = (job.current = new AbortController());
    start(true);
    report("");
    try {
      const response = await request(
        { action: "assemblyView", board: b.board },
        c.signal,
      );
      const data = await response.json();
      if (!response.ok || !data.model)
        throw Error(data.error || "KiCad assembly unavailable");
      show(Uint8Array.from(atob(data.model), (ch) => ch.charCodeAt(0)).buffer);
      report("KiCad GLB · " + data.components + " component models");
    } catch (e) {
      report(c.signal.aborted ? "Cancelled" : String(e));
    } finally {
      job.current = null;
      start(false);
    }
  }
  const [bottom, turn] = state(false),
    [failed, fail] = state(false);
  useEffect(() => {
    const host = el.current!;
    let cleanup = () => {},
      gone = false;
    Promise.all([
      import("three"),
      import("three/examples/jsm/controls/OrbitControls.js"),
    ])
      .then(async ([T, { OrbitControls }]) => {
        const group = asset
          ? (
              await new (
                await import("three/examples/jsm/loaders/GLTFLoader.js")
              ).GLTFLoader().parseAsync(asset, "")
            ).scene
          : null;
        if (gone) return;
        const scene = new T.Scene(),
          camera = new T.PerspectiveCamera(40, 1, 0.1, 5000),
          renderer = new T.WebGLRenderer({ antialias: true });
        host.appendChild(renderer.domElement);
        renderer.setClearColor("#0b121c");
        const controls = new OrbitControls(camera, renderer.domElement);
        const [x, y, w, h] = b.box,
          th = b.thickness;
        function box(
          X: number,
          Y: number,
          Z: number,
          W: number,
          H: number,
          D: number,
          color: string,
        ) {
          const mesh = new T.Mesh(
            new T.BoxGeometry(W, H, D),
            new T.MeshStandardMaterial({ color }),
          );
          mesh.position.set(X - x - w / 2, y + h / 2 - Y, Z);
          scene.add(mesh);
          return mesh;
        }
        if (group) {
          group.scale.setScalar(1000);
          group.rotation.x = Math.PI / 2;
          const bounds = new T.Box3().setFromObject(group);
          group.position.sub(bounds.getCenter(new T.Vector3()));
          scene.add(group);
        } else {
          box(x + w / 2, y + h / 2, 0, w, h, th, "#186153");
          for (const p of b.parts) {
            for (const a of p.pads)
              for (const side of [1, -1])
                if (
                  a.layer === "both" ||
                  a.layer === (side === 1 ? "F.Cu" : "B.Cu")
                )
                  box(
                    ...a.at,
                    (side * th) / 2,
                    ...a.size,
                    0.1,
                    "#ffd577",
                  ).rotation.z = (a.angle * Math.PI) / 180;
            box(...p.at, th / 2 + 1.7, 2, 2, 3, "#495465");
          }
          for (const { a, z, layer, width } of b.tracks) {
            if (!["F.Cu", "B.Cu"].includes(layer)) continue;
            box(
              (a[0] + z[0]) / 2,
              (a[1] + z[1]) / 2,
              ((layer === "F.Cu" ? 1 : -1) * th) / 2,
              Math.hypot(z[0] - a[0], z[1] - a[1]),
              width,
              0.05,
              "#ef9b53",
            ).rotation.z = Math.atan2(a[1] - z[1], z[0] - a[0]);
          }
        }
        scene.add(new T.AmbientLight(0xffffff, 1.8));
        const light = new T.DirectionalLight(0xffffff, 2);
        light.position.set(5, 12, 20);
        scene.add(light);
        camera.position.set(0, 0, Math.max(w, h) * 2 * (bottom ? -1 : 1));
        if (group)
          camera.position.set(
            w * 0.35,
            -h * 1.12,
            Math.max(w, h) * 1.55 * (bottom ? -1 : 1),
          );
        controls.update();
        function render() {
          renderer.render(scene, camera);
        }
        const ro = new ResizeObserver(() => {
          camera.aspect = host.clientWidth / host.clientHeight;
          camera.updateProjectionMatrix();
          renderer.setSize(host.clientWidth, host.clientHeight);
          render();
        });
        ro.observe(host);
        controls.addEventListener("change", render);
        cleanup = () => {
          ro.disconnect();
          controls.dispose();
          scene.traverse((m) => {
            if (m instanceof T.Mesh) {
              m.geometry.dispose();
              for (const mat of Array.isArray(m.material)
                ? m.material
                : [m.material])
                mat.dispose();
            }
          });
          renderer.dispose();
          renderer.domElement.remove();
        };
      })
      .catch(() => fail(true));
    return () => {
      gone = true;
      cleanup();
    };
  }, [b, bottom, asset]);
  return (
    <div style={{ position: "relative", minHeight: 0 }}>
      <div
        ref={el}
        style={{ position: "absolute", inset: 0, overflow: "hidden" }}
      />
      <div
        className="strip"
        style={{ position: "absolute", left: 12, top: 12, right: 12 }}
      >
        <button className="primary" onClick={assemble}>
          {loading
            ? "Cancel assembly"
            : asset
              ? "Simplified view"
              : "Load KiCad models"}
        </button>
        <button onClick={() => turn(!bottom)}>
          {failed
            ? "WebGL unavailable"
            : (bottom ? "Top" : "Bottom") +
              (asset ? " view" : " view · approximate bodies and outline")}
        </button>
        <strong role="status">{message}</strong>
        {asset && (
          <button
            onClick={() => {
              const link = document.createElement("a");
              link.href = URL.createObjectURL(
                new Blob([asset], { type: "model/gltf-binary" }),
              );
              link.download = "assembly.glb";
              link.click();
              setTimeout(() => URL.revokeObjectURL(link.href), 30000);
            }}
          >
            Export GLB
          </button>
        )}
      </div>
    </div>
  );
}
function Diagram({
  b,
  wire,
}: {
  b: Board;
  wire: (pair: string[][], net: string) => void;
}) {
  const [first, select] = state<string[]>();
  const parts = b.parts.map((p) => ({
    ...p,
    pads: p.pads.filter(
      (a, i) => p.pads.findIndex((v) => v.num === a.num) === i,
    ),
  }));
  let y = 40;
  const rows = parts.map((p) => {
    const top = y;
    y += p.pads.length * 26 + 64;
    return { ...p, top };
  });
  const names = Array.from(
    new Set(parts.flatMap((p) => p.pads.map((a) => a.net)).filter(Boolean)),
  );
  return (
    <div
      style={{
        overflow: "auto",
        minHeight: 0,
        height: "100%",
        position: "relative",
      }}
    >
      <div style={{ position: "absolute", inset: 0 }}>
        <button onClick={() => select(undefined)}>
          {first
            ? "From " + first.join(".") + " · cancel"
            : "Physical pins · click two pins to wire"}
        </button>
        <svg
          style={{ height: y, width: Math.max(440, 340 + names.length * 24) }}
        >
          {rows.map(({ ref, value, top, pads }) => (
            <g key={ref}>
              <rect
                x="20"
                y={top}
                width="160"
                height={pads.length * 26 + 36}
                rx="6"
                fill="#1a3044"
                stroke="#7795a2"
              />
              <text x="32" y={top + 22} fill="white">
                {ref} · {value}
              </text>
              {pads.map(({ num, net }, i) => {
                const k = names.indexOf(net),
                  py = top + 44 + i * 26,
                  px = 314 + k * 24,
                  c = "hsl(" + k * 89 + " 75% 70%)";
                return (
                  <g
                    key={num}
                    style={{ cursor: "pointer" }}
                    onClick={() => {
                      if (!first) select([ref, num]);
                      else {
                        wire([first, [ref, num]], "N_" + first.join("_"));
                        select(undefined);
                      }
                    }}
                  >
                    {net && (
                      <>
                        <path
                          d={`M180 ${py} H${px} V20`}
                          fill="none"
                          stroke={c}
                        />
                        <circle cx={px} cy={py} r="4" fill={c} />
                      </>
                    )}
                    <circle cx="180" cy={py} r="7" fill={net ? c : "#aaa"} />
                    <text x="34" y={py + 4} fill="white">
                      {num}　{net || "NC"}
                    </text>
                  </g>
                );
              })}
            </g>
          ))}
        </svg>
      </div>
    </div>
  );
}

function PairRules({
  board,
  apply,
}: {
  board: string;
  apply: (raw: string) => void;
}) {
  const [paired, choose] = state(false);
  const [result, set] = state<{
    rule: string;
    board?: string;
    lines: { name: string; length: number; points: number[][] }[];
    report: {
      violations: { description: string }[];
      unconnected_items: unknown[];
    };
  }>();
  const [err, error] = state("");
  const [busy, wait] = state(false);
  return (
    <details>
      <summary>Pair length and skew</summary>
      <p>
        Check _P and _N nets or route an aligned front pair with equal 45°
        fanouts. Save rules separately. Impedance and delay require engineering
        review.
      </p>
      <form
        onChange={() => {
          set(undefined);
          error("");
        }}
        onSubmit={async (e) => {
          e.preventDefault();
          const q = Object.fromEntries(new FormData(e.currentTarget));
          wait(true);
          set(undefined);
          error("");
          try {
            const d = await (
              await request({ board, action: "pair", paired, ...q })
            ).json();
            if (!d.report) throw Error(d.error || "Unable to check lengths");
            set(d);
          } catch (e) {
            error(String(e));
          } finally {
            wait(false);
          }
        }}
      >
        <fieldset disabled={busy}>
          <label>
            <input
              type="checkbox"
              checked={paired}
              onChange={(e) => choose(e.target.checked)}
            />
            Route an aligned pair
          </label>
          {paired && (
            <>
              <p>
                Requires two front pads per net and no existing pair tracks or
                zones. The entire board must pass DRC with no opens to apply.
              </p>
              {Object.entries({ width: 0.25, gap: 0.25, uncoupled: 2 }).map(
                ([key, v]) => (
                  <label key={key}>
                    {key} (mm)
                    <input
                      required
                      type="number"
                      min=".0001"
                      step=".0001"
                      name={key}
                      defaultValue={v}
                    />
                  </label>
                ),
              )}
            </>
          )}
          <label>
            Pair prefix
            <input name="stem" required defaultValue="DATA" />
          </label>
          {Object.entries({ minimum: 29.9, maximum: 32, skew: 0.1 }).map(
            ([name, value]) => (
              <label key={name}>
                {name === "skew" ? "maximum skew" : name + " length"} (mm)
                <input
                  type="number"
                  min=".0001"
                  max="9999"
                  step=".0001"
                  name={name}
                  defaultValue={value}
                  required
                />
              </label>
            ),
          )}
          <button>{paired ? "Preview pair route" : "Check pair rules"}</button>
        </fieldset>
      </form>
      {err && <p role="alert">{err}</p>}
      {result && (
        <>
          <p>
            Pair run · {result.report.violations.length} findings ·{" "}
            {result.report.unconnected_items.length} open
          </p>
          {result.lines.map((line) => (
            <p key={line.name}>
              {line.name} · {line.length.toFixed(4)} mm
            </p>
          ))}
          {result.board && (
            <button className="primary" onClick={() => apply(result.board!)}>
              Apply matched pair
            </button>
          )}
          {result.lines.length > 0 && !result.board && (
            <p>Route withheld. Resolve errors or open connections.</p>
          )}
          {result.report.violations.map((v, i) => (
            <p key={i}>{v.description}</p>
          ))}
          <button onClick={() => save("board.kicad_dru", result.rule)}>
            Save rule copy
          </button>
          <button
            onClick={() =>
              save("pair-drc.json", JSON.stringify(result.report, null, 2))
            }
          >
            Save pair report
          </button>
        </>
      )}
    </details>
  );
}
