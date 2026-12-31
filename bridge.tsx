type Channel = {
  postMessage: (v: unknown) => void;
  addEventListener: (key: string, f: (e: MessageEvent) => void) => void;
};
export const native = (window as unknown as { chrome?: { webview?: Channel } }).chrome
  ?.webview;
const tasks = new Map<string, (value: Response) => void>();
native?.addEventListener("message", ({ data }) => {
  const done = tasks.get(data.id);
  if (done) {
    tasks.delete(data.id);
    done(new Response(data.result, { status: data.status }));
  }
});
export function request(data: object, signal?: AbortSignal): Promise<Response> {
  const body = JSON.stringify(data);
  if (!native)
    return fetch("/api", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      signal,
    });
  const id = crypto.randomUUID();
  return new Promise((resolve, reject) => {
    tasks.set(id, resolve);
    signal?.addEventListener("abort", () => {
      if (tasks.delete(id)) {
        native.postMessage({ id, cancel: true });
        reject(new Error("Cancelled"));
      }
    });
    native.postMessage({ id, body });
  });
}
