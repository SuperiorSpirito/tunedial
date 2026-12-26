// Minimal tunedial client (Node 18+, Deno, Bun, browsers). Docs: https://tunedial.gitlab.io/
//   import { Tunedial } from "./tunedial.mjs";
//   const td = await Tunedial.create();                 // free trial key; or new Tunedial("td_...")
//   const DISCOUNT = { choose: { discount_pct: { type: "category", options: [0, 5, 10, 15, 20], current: 10 } },
//                      feedback: "money", cost: 18.00 };  // current: what you use today; cost: what one sale costs you
//   const choice = await td.ask("checkout discount", { id: "order_1042", ...DISCOUNT }, { discount_pct: 10 });
//   ...                                                 // show choice.discount_pct
//   await td.feedback("checkout discount", "order_1042", 29.00);   // what the customer paid; 0 if nothing was sold
// Your own id (an order or cart number, never an email or a name) links the two calls.
// Sending feedback again for the same id replaces the earlier one; the same value twice counts once.
// If tunedial cannot be reached, ask() returns your default and feedback() does nothing.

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

  // What to use now: an object with one entry per name in choose. Pass the setup (choose, feedback, cost, limits)
  // every time or only the first time. Returns fallback on any failure. result: the earlier name of feedback.
  async ask(name, { id, situation = [], goal, choose, feedback, result, waitHours, cost, limits, orderCost } = {},
            fallback = undefined) {
    const body = { name, situation };
    if (id !== undefined) body.id = String(id);
    if (goal) body.goal = goal;
    if (choose) body.choose = choose;
    if (feedback || result) body.feedback = feedback || result;
    if (waitHours !== undefined) body.wait_hours = waitHours;
    if (cost !== undefined) body.cost = cost;
    if (limits) body.limits = limits;
    if (orderCost !== undefined) body.order_cost = orderCost;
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
  // measures: what you measured, for limits, e.g. { seconds: 1.4 }.
  async feedback(name, id, feedback, { cost, measures } = {}) {
    const body = { name, id: String(id), feedback };
    if (cost !== undefined) body.cost = cost;
    if (measures) body.measures = measures;
    try { await this.#post("/v1/feedback", body, 2000); } catch {}
  }

  // The earlier name of feedback().
  async report(name, id, result, cost = undefined) {
    return this.feedback(name, id, result, { cost });
  }

  // The decision was never used: don't count its silence as "no".
  async cancel(name, id) {
    try { await this.#post("/v1/cancel", { name, id: String(id) }, 2000); } catch {}
  }
}
