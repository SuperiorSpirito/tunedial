// Minimal tunedial client (Node 18+, Deno, Bun, browsers). Docs: https://tunedial.gitlab.io/
//   import { Tunedial } from "./tunedial.mjs";
//   const td = await Tunedial.create();                 // free trial key; or new Tunedial("td_...")
//   const DISCOUNT = { goal: "discount", choose: { discount_pct: { type: "number", min: 0, max: 40 } },
//                      result: { type: "money" }, cost: 18.00 };       // cost: what one sale costs you
//   const choice = await td.ask("checkout discount", { id: "order_1042", ...DISCOUNT }, { discount_pct: 10 });
//   ...                                                 // show choice.discount_pct
//   await td.report("checkout discount", "order_1042", 29.00);   // what the customer paid; 0 if nothing was sold
// Your own id (an order or cart number, never an email or a name) links the two calls.
// If tunedial cannot be reached, ask() returns your default and report() does nothing.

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

  // What to use now: an object with one entry per name in choose. Pass the setup (choose, result, goal) every
  // time or only the first time. Returns fallback on any failure.
  async ask(name, { id, situation = [], goal, choose, result, waitHours, cost } = {}, fallback = undefined) {
    const body = { name, situation };
    if (id !== undefined) body.id = String(id);
    if (goal) body.goal = goal;
    if (choose) body.choose = choose;
    if (result) body.result = typeof result === "string" ? { type: result } : result;
    if (waitHours !== undefined) body.wait_hours = waitHours;
    if (cost !== undefined) body.cost = cost;
    try {
      const d = await this.#post("/v1/decide", body, this.timeoutMs);
      this.lastDecisionId = d.decision_id;
      return d.choice;
    } catch {
      this.lastDecisionId = null;
      return fallback;
    }
  }

  // What happened: "yes"/"no", an amount such as 29.00, or a number. 0 or "no" when nothing happened.
  async report(name, id, result, cost = undefined) {
    const body = { name, id: String(id), result };
    if (cost !== undefined) body.cost = cost;
    try { await this.#post("/v1/outcome", body, 2000); } catch {}
  }

  // The decision was never used: don't count its silence as "no".
  async cancel(name, id) {
    try { await this.#post("/v1/cancel", { name, id: String(id) }, 2000); } catch {}
  }
}
