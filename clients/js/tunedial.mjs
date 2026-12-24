// Minimal tunedial client (Node 18+, Deno, Bun, browsers). Docs: https://tunedial-production.up.railway.app/
//   import { Tunedial } from "./tunedial.mjs";
//   const td = await Tunedial.create();                 // free trial key; or new Tunedial("td_...")
//   const dial = await td.dial("timeout_s", { min: 0.5, max: 60 });
//   const [decisionId, timeout] = await td.value(dial, [], 10);
//   ...
//   await td.report(decisionId, reward);                // higher is better, any time later
// If tunedial cannot be reached, value() returns your default and report() does nothing.

const BASE = "https://tunedial-production.up.railway.app";

export class Tunedial {
  constructor(apiKey, { base = BASE, timeoutMs = 500 } = {}) {
    this.base = base.replace(/\/$/, "");
    this.timeoutMs = timeoutMs;
    this.headers = { "X-API-Key": apiKey, "Content-Type": "application/json" };
  }

  static async create(opts = {}) {
    const r = await fetch(`${opts.base || BASE}/v1/keys`, { method: "POST" });
    const { api_key } = await r.json();          // save it and reuse it
    return new Tunedial(api_key, opts);
  }

  async #post(path, body, timeoutMs) {
    const r = await fetch(this.base + path, {
      method: "POST", headers: this.headers, body: JSON.stringify(body),
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!r.ok) throw new Error(`tunedial ${r.status}: ${await r.text()}`);
    return r.json();
  }

  async dial(name, { min, max, contextSize = 0, options, logScale = false } = {}) {
    const body = options ? { name, options, context_size: contextSize }
                         : { name, min_value: min, max_value: max, context_size: contextSize, log_scale: logScale };
    return (await this.#post("/v1/dials", body, 10000)).dial_id;
  }

  async value(dialId, context = [], fallback = undefined) {
    try {
      const d = await this.#post("/v1/decide", { dial_id: dialId, context }, this.timeoutMs);
      return [d.decision_id, d.value ?? d.values ?? d.option];
    } catch {
      return [null, fallback];
    }
  }

  async report(decisionId, reward) {
    if (!decisionId) return;
    try { await this.#post("/v1/outcome", { decision_id: decisionId, reward: Number(reward) }, 2000); } catch {}
  }
}
