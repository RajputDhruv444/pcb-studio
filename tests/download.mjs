import assert from "node:assert/strict";
import { sign, generateKeyPairSync, createHash } from "node:crypto";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { download, inspectStaged, recover } from "../scripts/stage.mjs";
const { privateKey, publicKey: key } = generateKeyPairSync("ed25519");
const dir = mkdtempSync(join(tmpdir(), "update-test-"));
const bytes = Buffer.from("inert stream");
const policy = { key, installed: "0.3.0", channel: "stable" };
const file = "PCB-Studio-Setup-x64.exe";
const data = {
  repo: "RajputDhruv444/pcb-studio",
  version: "0.4.0",
  file,
  notes: "testing",
  size: bytes.length,
  channel: "stable",
  platform: "win-x64",
  sha256: createHash("sha256").update(bytes).digest("hex"),
};
function fetchTest(transport, changes = {}, progress) {
  const b = Buffer.from(JSON.stringify({ ...data, ...changes }));
  return download(dir, policy, b, sign(null, b, privateKey), {
    transport,
    progress,
  });
}
try {
  let calls = 0;
  await assert.rejects(
    fetchTest(
      () => {
        calls++;
      },
      { file: "../test" },
    ),
    /unknown file/,
  );
  assert.equal(calls, 0);
  await assert.rejects(
    fetchTest(() => Response.redirect("https://example.org/wrong")),
    /redirect/,
  );
  await assert.rejects(
    fetchTest(
      () => new Response(bytes, { headers: { "content-length": "99" } }),
    ),
    /refused/,
  );
  await assert.rejects(
    fetchTest(() => new Response(bytes.subarray(1))),
    /integrity/,
  );
  assert.equal(recover(dir), "");
  let size = 0;
  await fetchTest(
    (url, options) => {
      assert.equal(options.credentials, "omit");
      assert.equal(options.redirect, "manual");
      if (!calls++) {
        assert.equal(
          url.pathname,
          "/RajputDhruv444/pcb-studio/releases/download/v0.4.0/" + file,
        );
        return Response.redirect(
          "https://release-assets.githubusercontent.com/fixture",
        );
      }
      return new Response(bytes);
    },
    {},
    (n) => {
      size = n;
    },
  );
  assert.equal(size, bytes.length);
  assert.deepEqual(await inspectStaged(dir, policy), data);
  const active = recover(dir);
  await assert.rejects(
    fetchTest(
      () => new Response(bytes),
      { version: "0.5.0" },
      () => {
        throw Error("interrupted");
      },
    ),
    /interrupted/,
  );
  assert.equal(recover(dir), active);
  writeFileSync(join(dir, active, file), Buffer.alloc(bytes.length));
  await assert.rejects(inspectStaged(dir, policy), /integrity/);
  console.log(
    "Signed download, redirect, staging interruption and post-stage checks passed",
  );
} finally {
  rmSync(dir, { recursive: true, force: true });
}
