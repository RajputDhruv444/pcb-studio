// Offline release qualification only. The caller supplies a trusted, private,
// single-writer staging directory and a key from outside the package.
import { verify, createHash } from "node:crypto";
import {
  mkdirSync,
  readFileSync,
  writeFileSync,
  renameSync,
  mkdtempSync,
  rmSync,
  existsSync,
  readdirSync,
  createReadStream,
  createWriteStream,
} from "node:fs";
import { join } from "node:path";
import { pipeline } from "node:stream/promises";

function version(s) {
  if (
    typeof s !== "string" ||
    !/^(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,3})$/.test(s)
  )
    throw Error("invalid version");
  return s.split(".").reduce((a, b) => a * 10000 + Number(b), 0);
}
const hash = () => createHash("sha256");
function manifest(bytes, sig, { key, channel, installed, engines }) {
  if (
    key.asymmetricKeyType !== "ed25519" ||
    bytes.length > 65536 ||
    !verify(null, bytes, key, sig)
  )
    throw Error("signature");
  const m = JSON.parse(bytes);
  if (
    m.repo !== "RajputDhruv444/pcb-studio" ||
    m.platform !== "win-x64" ||
    !["preview", "stable"].includes(channel) ||
    m.channel !== channel ||
    version(m.version) <= version(installed)
  )
    throw Error("incompatible");
  if (m.file === "PCB-Studio-Update-x64.exe") {
    if (
      m.from !== installed ||
      !/^[a-f0-9]{64}$/.test(engines) ||
      m.engines !== engines
    )
      throw Error("full setup required");
  } else if (m.file !== "PCB-Studio-Setup-x64.exe") throw Error("unknown file");
  if (
    !Number.isSafeInteger(m.size) ||
    m.size < 1 ||
    m.size > 4 * 1024 ** 3 ||
    typeof m.sha256 !== "string" ||
    !/^[a-f0-9]{64}$/.test(m.sha256) ||
    typeof m.notes !== "string"
  )
    throw Error("metadata");
  return m;
}
function point(root, name) {
  writeFileSync(join(root, "next"), name, { flag: "wx" });
  renameSync(join(root, "next"), join(root, "current"));
}
function current(root) {
  const f = join(root, "current");
  if (!existsSync(f)) return "";
  const id = readFileSync(f, "utf8");
  if (!/^candidate-[a-zA-Z0-9]{6}$/.test(id)) throw Error("invalid state");
  return id;
}
export function recover(root) {
  mkdirSync(root, { recursive: true, mode: 0o700 });
  rmSync(join(root, "next"), { force: true });
  for (const name of readdirSync(root))
    if (/^partial-[a-zA-Z0-9]{6}$/.test(name))
      rmSync(join(root, name), { recursive: true });
  return current(root);
}
async function check(stream, m, dest, progress) {
  const digest = hash();
  let size = 0;
  async function* chunks(input) {
    for await (const chunk of input) {
      size += chunk.length;
      if (size > m.size) throw Error("oversize");
      digest.update(chunk);
      progress(size, m.size);
      yield chunk;
    }
  }
  await pipeline(stream, chunks, dest);
  if (size !== m.size || digest.digest("hex") !== m.sha256)
    throw Error("integrity");
}
export async function stage(
  root,
  policy,
  bytes,
  sig,
  source,
  progress = () => {},
) {
  bytes = Buffer.from(bytes);
  sig = Buffer.from(sig);
  const m = manifest(bytes, sig, policy);
  const previous = recover(root);
  if (previous) {
    const dir = join(root, previous);
    const prior = manifest(
      readFileSync(join(dir, "manifest")),
      readFileSync(join(dir, "signature")),
      policy,
    );
    if (version(m.version) <= version(prior.version))
      throw Error("stale candidate");
  }
  const dir = mkdtempSync(join(root, "partial-"));
  try {
    await check(
      source,
      m,
      createWriteStream(join(dir, m.file), { flags: "wx" }),
      progress,
    );
    writeFileSync(join(dir, "manifest"), bytes);
    writeFileSync(join(dir, "signature"), sig);
    writeFileSync(join(dir, "previous"), previous);
    const name = "candidate-" + dir.slice(-6);
    renameSync(dir, join(root, name));
    point(root, name);
    return m;
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
export async function rollback(root, policy) {
  const active = current(root);
  if (!active) throw Error("nothing staged");
  const prev = readFileSync(join(root, active, "previous"), "utf8");
  if (!/^candidate-[a-zA-Z0-9]{6}$/.test(prev))
    throw Error("no previous package");
  const dir = join(root, prev);
  const m = manifest(
    readFileSync(join(dir, "manifest")),
    readFileSync(join(dir, "signature")),
    policy,
  );
  await check(
    createReadStream(join(dir, m.file)),
    m,
    async function (input) {
      for await (const chunk of input) void chunk;
    },
    () => {},
  );
  point(root, prev);
  return m;
}

// Re-read the active package from disk before showing it as verified.
// No executable is launched, even after successful validation.
export async function inspectStaged(root, policy) {
  const id = current(root);
  if (!id) throw Error("nothing staged");
  const dir = join(root, id);
  const m = manifest(
    readFileSync(join(dir, "manifest")),
    readFileSync(join(dir, "signature")),
    policy,
  );
  await check(
    createReadStream(join(dir, m.file)),
    m,
    async function (input) {
      for await (const chunk of input) void chunk;
    },
    () => {},
  );
  return m;
}

// A trusted release service supplies the signed metadata independently.
// Resolve the payload only from its canonical release and reject other hosts.
export async function download(
  root,
  policy,
  bytes,
  sig,
  { signal, progress, transport = fetch } = {},
) {
  bytes = Buffer.from(bytes);
  sig = Buffer.from(sig);
  const m = manifest(bytes, sig, policy);
  const deadline = AbortSignal.timeout(15 * 60 * 1000);
  const cancel = signal ? AbortSignal.any([signal, deadline]) : deadline;
  const url = new URL(
    "https://github.com/RajputDhruv444/pcb-studio/releases/download/v" +
      m.version +
      "/" +
      m.file,
  );
  const options = {
    redirect: "manual",
    credentials: "omit",
    referrerPolicy: "no-referrer",
    signal: cancel,
  };
  let response = await transport(url, options);
  if ([301, 302, 303, 307, 308].includes(response.status)) {
    await response.body?.cancel();
    const redirect = new URL(response.headers.get("location"));
    if (
      redirect.origin !== "https://release-assets.githubusercontent.com" ||
      redirect.username ||
      redirect.password
    )
      throw Error("untrusted redirect");
    response = await transport(redirect, options);
  }
  const size = response.headers.get("content-length");
  if (
    response.status !== 200 ||
    !response.body ||
    (size !== null && size !== String(m.size))
  ) {
    await response.body?.cancel();
    throw Error("download refused");
  }
  try {
    return await stage(root, policy, bytes, sig, response.body, progress);
  } finally {
    if (!response.body.locked) await response.body.cancel().catch(() => {});
  }
}
