import React, { useEffect, useState } from "react";
import { request } from "./bridge";
type Entry = {
  id: string;
  fp: string;
  description: string;
  url: string;
  mount: string;
};
type Info = {
  fp: string;
  reason: string;
  pins: [string, string, string, number, number][];
  pads: {
    x: number;
    y: number;
    num: string;
    w: number;
    h: number;
    angle: number;
    drill: number;
  }[];
};
async function data(fields: object, signal: AbortSignal) {
  const r = await request({ action: "library", ...fields }, signal);
  const d = await r.json();
  if (!r.ok || d.error)
    throw Error(d.error || d.detail || "Library unavailable");
  return d;
}
function preview(d: Info) {
  const points = d.pads.flatMap((p) => [
    [p.x - p.w, p.y - p.h],
    [p.x + p.w, p.y + p.h],
  ]);
  const xs = points.map((p) => p[0]),
    ys = points.map((p) => p[1]);
  const x = Math.min(...xs),
    y = Math.min(...ys);
  return (
    points.length > 0 && (
      <svg
        style={{ height: 155 }}
        viewBox={[
          x - 1,
          y - 1,
          Math.max(...xs) - x + 2,
          Math.max(...ys) - y + 2,
        ].join(" ")}
      >
        {d.pads.map((p, i) => (
          <g key={i} transform={`translate(${p.x} ${p.y}) rotate(${-p.angle})`}>
            <title>
              {p.num} · {p.w} × {p.h} mm
            </title>
            <rect
              x={-p.w / 2}
              y={-p.h / 2}
              width={p.w}
              height={p.h}
              fill="#efbf70"
            />
            <circle r={p.drill / 2} fill="#192434" />
          </g>
        ))}
      </svg>
    )
  );
}
export function Library({
  place,
}: {
  place: (key: string, fp: string) => void;
}) {
  const [query, filter] = useState("NE555P"),
    [mount, setMount] = useState(""),
    [footprints, mode] = useState(false),
    [items, list] = useState<Entry[]>([]),
    [entry, pick] = useState<Entry>(),
    [info, detail] = useState<Info>(),
    [error, fail] = useState(""),
    [override, assign] = useState("");
  const [stars, star] = useState<string[]>(() =>
    JSON.parse(localStorage.getItem("stars") || "[]"),
  );
  useEffect(() => {
    const c = new AbortController();
    const t = setTimeout(() => {
      fail("");
      data({ query, mount, footprints }, c.signal)
        .then((d) => list(d.items))
        .catch((e) => {
          if (!c.signal.aborted) fail(String(e));
        });
    }, 300);
    return () => {
      clearTimeout(t);
      c.abort();
    };
  }, [query, mount, footprints]);
  useEffect(() => {
    detail(undefined);
    if (!entry) return;
    const c = new AbortController();
    fail("");
    data({ key: entry.id, override }, c.signal)
      .then(detail)
      .catch((e) => {
        if (!c.signal.aborted) fail(String(e));
      });
    return () => c.abort();
  }, [entry, override]);
  return (
    <>
      <h3>KiCad 9 · offline</h3>
      <input
        aria-label="Search KiCad"
        placeholder="Part, keywords or package"
        value={query}
        onChange={(e) => filter(e.target.value)}
      />
      <select value={mount} onChange={(e) => setMount(e.target.value)}>
        <option value="">All packages</option>
        <option>THT</option>
        <option>SMD</option>
      </select>
      <button onClick={() => mode(!footprints)}>
        {footprints ? "Browse symbols" : "Browse footprints"}
      </button>
      {stars.length > 0 && (
        <select
          value=""
          onChange={(e) => {
            const v = e.target.value;
            mode(v.startsWith("Footprint/"));
            filter(v.replace("Footprint/", ""));
            setMount("");
          }}
        >
          <option value="">★ Favorites</option>
          {stars.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      )}
      {error && <b>{error}</b>}
      <div style={{ maxHeight: 180, overflow: "auto" }}>
        {items.map((e) => (
          <button
            style={{ overflowWrap: "anywhere", textAlign: "left" }}
            key={e.id}
            onClick={() => {
              assign("");
              pick(e);
            }}
          >
            {e.id}
          </button>
        ))}
      </div>
      {entry && (
        <article>
          <strong>{entry.id}</strong>
          <p>{entry.description}</p>
          <p>{entry.url}</p>
          <button
            onClick={() => {
              const a = stars.includes(entry.id)
                ? stars.filter((s) => s !== entry.id)
                : [entry.id, ...stars];
              star(a);
              localStorage.setItem("stars", JSON.stringify(a));
            }}
          >
            {stars.includes(entry.id) ? "★ Remove" : "☆ Favorite"}
          </button>
          {!entry.id.startsWith("Footprint/") && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                assign(String(new FormData(e.currentTarget).get("fp")));
              }}
              key={entry.id}
            >
              <input
                name="fp"
                placeholder="Library:Footprint"
                defaultValue={entry.fp}
              />
              <button>Check assignment</button>
            </form>
          )}
          {info && (
            <>
              {preview(info)}
              <p>
                {info.fp} · {info.pads.length} pads · bounds preview
              </p>
              {info.reason ? (
                <b>{info.reason}</b>
              ) : (
                <button
                  className="primary"
                  onClick={() => place(entry.id, override)}
                >
                  Place on board
                </button>
              )}
              <p>
                Check pin functions and orientation against the datasheet.
                Matching numbers alone cannot establish compatibility.
              </p>
              {info.pins.map(([n, name, type], i) => (
                <div key={i}>
                  {n} · {name} · {type}
                </div>
              ))}
            </>
          )}
        </article>
      )}
    </>
  );
}
