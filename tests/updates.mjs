import { generateKeyPairSync, sign, createHash } from "node:crypto";
import {
  mkdtempSync,
  rmSync,
  writeFileSync,
  mkdirSync,
  existsSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";
import { stage, recover, rollback } from "../scripts/stage.mjs";
const { privateKey, publicKey: key } = generateKeyPairSync("ed25519");
const root = mkdtempSync(join(tmpdir(), "qualification-"));
const policy = {
  key,
  channel: "preview",
  installed: "0.2.0",
  engines: "a".repeat(64),
};
const chunk = Buffer.from("inert sample");
const meta = {
  repo: "RajputDhruv444/pcb-studio",
  platform: "win-x64",
  channel: "preview",
  version: "0.3.0",
  file: "PCB-Studio-Setup-x64.exe",
  notes: "preview",
  size: chunk.length,
  sha256: createHash("sha256").update(chunk).digest("hex"),
};
function run(changes = {}, data = chunk, signer = privateKey) {
  const bytes = Buffer.from(JSON.stringify({ ...meta, ...changes }));
  return stage(root, policy, bytes, sign(null, bytes, signer), [data]);
}
try {
  for (const change of [
    { file: "../setup.exe" },
    { channel: "stable" },
    { version: "0.2.0" },
    { platform: "linux" },
    { size: 2 },
    { file: "PCB-Studio-Update-x64.exe" },
  ])
    await assert.rejects(run(change));
  await assert.rejects(
    run({}, chunk, generateKeyPairSync("ed25519").privateKey),
    /signature/,
  );
  await assert.rejects(run({}, Buffer.alloc(chunk.length)), /integrity/);
  await run();
  const first = recover(root);
  await assert.rejects(run(), /stale/);
  mkdirSync(join(root, "partial-123456"));
  writeFileSync(join(root, "next"), "invalid");
  assert.equal(recover(root), first);
  assert(!existsSync(join(root, "partial-123456")));
  const update = {
    version: "0.4.0",
    file: "PCB-Studio-Update-x64.exe",
    from: policy.installed,
    engines: policy.engines,
  };
  await run(update);
  assert.notEqual(recover(root), first);
  await rollback(root, policy);
  assert.equal(recover(root), first);
  await run(update);
  writeFileSync(join(root, first, meta.file), Buffer.alloc(chunk.length));
  await assert.rejects(rollback(root, policy), /integrity/);
  console.log("Signed staging, rejection, interruption and rollback passed");
} finally {
  rmSync(root, { recursive: true, force: true });
}
