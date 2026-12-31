import React, { useState } from "react";
import { native, request } from "./bridge";
const sizes = {
  avr: "AVR GCC 16.1 · 166 MB",
  esp: "Espressif GCC and QEMU · 283 MB",
  logic: "OSS CAD Suite · 567 MB",
};
export function LabPack({ pack }: { pack: keyof typeof sizes }) {
  const [job, set] = useState<AbortController | null>(null),
    [status, show] = useState("");
  if (!native) return null;
  async function install() {
    const c = new AbortController();
    set(c);
    show("Downloading and verifying upstream archives…");
    try {
      const response = await request({ action: "installLab", pack }, c.signal);
      const result = await response.json();
      if (!response.ok || result.installed !== pack)
        throw Error(result.error || "Tool installation failed");
      show("Installed for this Windows account. Ready to run.");
    } catch (e) {
      show(String(e));
    } finally {
      set(null);
    }
  }
  return (
    <div className="strip">
      <button disabled={!!job} onClick={install}>
        Install {sizes[pack]}
      </button>
      {job && (
        <>
          <progress />
          <button onClick={() => job.abort()}>Cancel download</button>
        </>
      )}
      <small role="status">
        {status || "Optional download from GitHub. No project files are sent."}
      </small>
    </div>
  );
}
