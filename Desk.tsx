import React, { useEffect, useRef, useState } from "react";
import { request } from "./bridge";
const menus: Record<string, Record<string, string>> = {
  File: {
    "Open board": "Import",
    "Save board copy": "Save",
    "Sheet projects": "Sheet",
  },
  Edit: { "Edit layout": "Edit", "Physical wiring": "Circuit" },
  View: {
    "3D Viewer": "3D",
    "Toggle projects": "Left",
    "Toggle inspector": "Right",
  },
  Project: {
    "Home & guide": "Home",
    Components: "Library",
    "Inventory and BOM": "BOM",
    Robotics: "Robotics",
  },
  Design: {
    Schematic: "Sheet",
    "PCB Layout": "Inspect",
    "AI Designer": "AI Designer",
    Autorouting: "Route",
  },
  Simulation: {
    "Circuit Simulation": "Lab",
    "Firmware Lab": "Firmware Lab",
    "Digital Logic": "Digital Logic",
  },
  Manufacture: { Fabrication: "Print", "CNC Milling": "CNC Milling" },
  Tools: { "Engineering Tools": "Calc", "Command search": "Search" },
  Help: { Walkthrough: "Home", "Native tools": "Professional" },
};
export function Desk({ go }: { go: (s: string) => void }) {
  const [menu, show] = useState(""),
    [query, filter] = useState("");
  const bar = useRef<HTMLDivElement>(null);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.key === "Escape") show("");
      if (e.ctrlKey && e.key.toLowerCase() === "k") {
        e.preventDefault();
        show("Search");
        filter("");
      }
    }
    function close(e: MouseEvent) {
      if (!bar.current?.contains(e.target as Node)) show("");
    }
    document.addEventListener("keydown", key);
    document.addEventListener("pointerdown", close);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("pointerdown", close);
    };
  }, []);
  const cmds =
    menu === "Search"
      ? Object.assign({}, ...Object.values(menus))
      : menus[menu];
  const actions = Object.entries(cmds || {}).filter(
    ([t]) => menu !== "Search" || t.toLowerCase().includes(query.toLowerCase()),
  );
  function choose(id: string) {
    if (id === "Search") {
      filter("");
      show("Search");
    } else {
      show("");
      go(id);
    }
  }
  return (
    <div ref={bar} className="menubar">
      {Object.keys(menus).map((m) => (
        <div key={m}>
          <button
            aria-expanded={menu === m}
            onClick={() => show(menu === m ? "" : m)}
          >
            {m}
          </button>
          {menu === m && (
            <div className="popup">
              {actions.map(([t, id]) => (
                <button key={t} onClick={() => choose(String(id))}>
                  {t}
                </button>
              ))}
            </div>
          )}
        </div>
      ))}
      <i />
      <div>
        <button onClick={() => choose("Search")}>⌕ Commands　Ctrl K</button>
        {menu === "Search" && (
          <div className="popup palette">
            <input
              autoFocus
              aria-label="Find command"
              placeholder="Find a tool"
              value={query}
              onChange={(e) => filter(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && actions.length)
                  choose(String(actions[0][1]));
              }}
            />
            {actions.map(([t, id]) => (
              <button key={t} onClick={() => choose(String(id))}>
                {t}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
export function Home({ go }: { go: (t: string) => void }) {
  const [step, select] = useState(0);
  const steps = [
    [
      "Sheet",
      "Draw the circuit",
      "Select LED template or insert a header, resistor and LED. Click pins in pairs, then check ERC and save your project.",
    ],
    [
      "Sheet",
      "Generate a layout",
      "Choose dimensions and layers. Generate PCB replaces the working board. Save a copy first.",
    ],
    [
      "Inspect",
      "Verify copper",
      "Inspect open nets and DRC. Review the actual geometry in Professional mode before manufacturing.",
    ],
    [
      "Print",
      "Make a proof",
      "Choose Linked sheet + fabrication ZIP. Print at 100% and measure the 50 mm calibration mark.",
    ],
  ];
  return (
    <div className="bench labspace">
      <h3>Getting started · {step + 1} / 4</h3>
      <h2>{steps[step][1]}</h2>
      <p>{steps[step][2]}</p>
      <div className="strip">
        <button disabled={!step} onClick={() => select(step - 1)}>
          Back
        </button>
        <button onClick={() => select((step + 1) % 4)}>
          {step === 3 ? "Restart" : "Next"}
        </button>
        <button className="primary" onClick={() => go(steps[step][0])}>
          Open {steps[step][0]}
        </button>
      </div>
      <h3>Workspaces</h3>
      <div className="labgrid">
        {[
          "AI Designer",
          "Sheet",
          "Inspect",
          "Library",
          "Lab",
          "Firmware Lab",
          "Robotics",
          "Digital Logic",
          "3D",
          "Print",
          "CNC Milling",
          "Calc",
        ].map((s) => (
          <button key={s} onClick={() => go(s)}>
            {s} ↗
          </button>
        ))}
      </div>
      <h3>Project ownership</h3>
      <p>
        Use Basic for local working copies. Keep complex projects in the native
        manager. Basic changes never merge into that master automatically.
      </p>
    </div>
  );
}
export function Robotics({ go }: { go: (t: string) => void }) {
  const [part, set] = useState<any>(),
    [err, error] = useState("");
  return (
    <div className="bench labspace">
      <h2>Robotics</h2>
      <p>
        Inspect the installed KiCad symbol and numbered pads before using
        Library to place a part. Confirm the exact revision against the
        manufacturer drawing.
      </p>
      <div className="strip">
        {[
          "MCU_Module:Arduino_UNO_R3",
          "MCU_Module:Arduino_Nano_v3.x",
          "MCU_Module:RaspberryPi_Pico",
          "Driver_Motor:L293D",
          "Sensor_Motion:MPU-6050",
        ].map((key) => (
          <button
            key={key}
            onClick={async () => {
              set(null);
              error("");
              try {
                const d = await (
                  await request({ action: "library", key })
                ).json();
                if (d.error || d.reason) throw Error(d.error || d.reason);
                set({ ...d, key });
              } catch (e) {
                error(String(e));
              }
            }}
          >
            {key.split(":")[1]}
          </button>
        ))}
      </div>
      <p>
        Use AI Designer to open the editable Uno ultrasonic alarm or motor
        driver. In Firmware Lab, select the matching lesson. D3/D4 simulate
        trigger and echo. D5–D7 drive the virtual H-bridge, with A0 for speed
        and D2 for reverse. ESP32 tests cover UART only.
      </p>
      <button onClick={() => go("AI Designer")}>Open circuit templates</button>
      <button onClick={() => go("Firmware Lab")}>Open Firmware Lab</button>
      {err && <b>{err}</b>}
      {part && (
        <>
          <h3>
            {part.key} · {part.pins.length} pins
          </h3>
          <p>{part.fp}</p>
          <div className="labgrid">
            {part.pins.map(([n, name, type]: string[]) => (
              <code key={n}>
                {n} · {name} · {type}
              </code>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
