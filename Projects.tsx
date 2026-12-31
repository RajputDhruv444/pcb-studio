import React, { useEffect, useState } from "react";
type Board = {
  board: string;
  parts: { name: string; value: string; ref: string }[];
  tracks: {
    net: string;
    hole: number;
    width: number;
    a: number[];
    z: number[];
  }[];
};
type Revision = {
  id: number;
  name: string;
  board: string;
  parts: number;
  traces: number;
};
function db(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const r = indexedDB.open("studio", 1);
    r.onupgradeneeded = () =>
      r.result.createObjectStore("revisions", { keyPath: "id" });
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
  });
}
export function Projects({
  b,
  name,
  restore,
}: {
  b: Board;
  name: string;
  restore: (r: Revision) => void;
}) {
  const [records, refresh] = useState<Revision[]>([]),
    [err, error] = useState("");
  async function update(value?: Revision | number) {
    try {
      const store = await db();
      const tx = store.transaction("revisions", "readwrite");
      const table = tx.objectStore("revisions");
      if (typeof value === "number") table.delete(value);
      else if (value) table.add(value);
      const result = table.getAll();
      tx.oncomplete = () => {
        refresh(result.result.reverse());
        store.close();
      };
      tx.onabort = () => {
        error("Unable to save. Check local storage space.");
        store.close();
      };
    } catch (e) {
      error(String(e));
    }
  }
  useEffect(() => {
    update();
  }, []);
  return (
    <details>
      <summary>Local revisions · {records.length}</summary>
      <button
        onClick={() => {
          const label = prompt("Revision name", name);
          if (label)
            update({
              name: label.slice(0, 100),
              id: Date.now(),
              board: b.board,
              parts: b.parts.length,
              traces: b.tracks.length,
            });
        }}
      >
        Save revision
      </button>
      {err && <b>{err}</b>}
      {records.map((r) => (
        <article key={r.id}>
          {r.name}
          <p>
            {new Date(r.id).toLocaleString()}
            <br />Δ {b.parts.length - r.parts} parts ·{" "}
            {b.tracks.length - r.traces} tracks/vias
          </p>
          <button onClick={() => restore(r)}>Restore</button>
          <button
            onClick={() => {
              if (confirm("Delete this local revision?")) update(r.id);
            }}
          >
            Delete
          </button>
        </article>
      ))}
    </details>
  );
}
type Supply = { price?: string; stock?: string; alternate?: string };
export function Materials({
  b,
  save,
}: {
  b: Board;
  save: (name: string, data: string) => void;
}) {
  const [inv, change] = useState<Record<string, Supply>>(() =>
    JSON.parse(localStorage.getItem("stock.v1") || "{}"),
  );
  const groups = new Map<string, string[]>();
  b.parts.forEach((p) => {
    const k = JSON.stringify([p.value, p.name]);
    groups.set(k, [...(groups.get(k) || []), p.ref]);
  });
  const rows = [...groups].map(([k, refs]) => [
    ...JSON.parse(k),
    refs.join(" "),
    refs.length,
    inv[k]?.price || "",
    inv[k]?.stock || "",
    inv[k]?.alternate || "",
  ]);
  const known = rows.filter((r) => r[4] !== "");
  const totals = new Map<string, number>();
  b.tracks
    .filter((t) => !t.hole)
    .forEach((t) =>
      totals.set(
        t.net,
        (totals.get(t.net) || 0) + Math.hypot(t.a[0] - t.z[0], t.a[1] - t.z[1]),
      ),
    );
  return (
    <div className="bench">
      <h2>Bill of materials</h2>
      <p>
        {b.parts.length} parts • {groups.size} groups • priced subtotal{" "}
        {known.reduce((s, r) => s + r[3] * Number(r[4]), 0).toFixed(2)} ·{" "}
        {rows.length - known.length} unpriced groups
      </p>
      <button
        onClick={() =>
          save(
            "inventory.csv",
            [
              [
                "Value",
                "Footprint",
                "References",
                "Qty",
                "Unit price",
                "Stock",
                "Alternative",
              ],
              ...rows,
            ]
              .map((row) =>
                row
                  .map(
                    (v) =>
                      '"' +
                      String(v)
                        .replace(/^([\s]*[=+@-])/, "'$1")
                        .replaceAll('"', '""') +
                      '"',
                  )
                  .join(","),
              )
              .join("\r\n"),
          )
        }
      >
        ↓ Inventory CSV
      </button>
      <p>
        User estimates in one currency. Groups share value and footprint. Verify
        actual order codes and substitutes.
      </p>
      {[...groups].map(([k, refs]) => (
        <article key={k}>
          {JSON.parse(k).join(" · ")} × {refs.length}
          <p>{refs.join(" ")}</p>
          <div className="fields">
            {(["price", "stock", "alternate"] as const).map((field) => (
              <label key={field}>
                {field}
                <input
                  type={field === "alternate" ? "text" : "number"}
                  min="0"
                  step={field === "price" ? "any" : "1"}
                  value={inv[k]?.[field] || ""}
                  onChange={(e) => {
                    if (!e.target.validity.valid) return;
                    const data = {
                      ...inv,
                      [k]: { ...inv[k], [field]: e.target.value },
                    };
                    localStorage.setItem("stock.v1", JSON.stringify(data));
                    change(data);
                  }}
                />
              </label>
            ))}
          </div>
        </article>
      ))}
      <h3>Segment lengths · {b.tracks.filter((t) => t.hole).length} vias</h3>
      <p>
        Endpoint distances exclude via barrels and approximate arcs as chords.
      </p>
      {[...totals].map(([n, len]) => (
        <p key={n}>
          {n || "No net"} · {len.toFixed(3)} mm
        </p>
      ))}
    </div>
  );
}
