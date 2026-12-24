"""Minimal tunedial client: ask what to use, use it, report what happened.

    from tunedial_client import Tunedial
    td = Tunedial()                     # creates a free trial key; or Tunedial(api_key="td_...")
    DISCOUNT = dict(goal="discount", choose={"discount_pct": {"type": "number", "min": 0, "max": 40}},
                    result={"type": "money"}, cost=18.00)     # cost: what one sale costs you
    choice = td.ask("checkout discount", id="order_1042", default={"discount_pct": 10}, **DISCOUNT)
    ...                                 # show choice["discount_pct"]
    td.report("checkout discount", "order_1042", 29.00)   # what the customer paid; 0 if nothing was sold

Your own id (an order or cart number, never an email or a name) links the two calls, so you keep nothing of ours.
If tunedial cannot be reached, ask() returns your default and report() does nothing, so your code never waits.
Docs: https://tunedial.gitlab.io/
"""
import requests

BASE = "https://tunedial-production.up.railway.app"


class Tunedial:
    def __init__(self, api_key=None, base=BASE, timeout=0.5):
        self.base, self.timeout = base.rstrip("/"), timeout
        if api_key is None:
            api_key = requests.post(f"{self.base}/v1/keys", timeout=10).json()["api_key"]   # save it and reuse it
        self.api_key = api_key
        self.h = {"X-API-Key": api_key}

    def ask(self, name, id=None, situation=(), default=None, goal=None, choose=None, result=None, wait_hours=None,
            cost=None):
        """What to use now: a dict with one entry per name in choose. Pass the setup (choose, result, goal) every
        time or only the first time: the first call creates the decision. Returns default on any failure."""
        body = {"name": name, "situation": list(situation)}
        if id is not None:
            body["id"] = str(id)
        if isinstance(result, str):
            result = {"type": result}
        for k, v in (("goal", goal), ("choose", choose), ("result", result), ("wait_hours", wait_hours),
                     ("cost", cost)):
            if v is not None:
                body[k] = v
        try:
            r = requests.post(f"{self.base}/v1/decide", headers=self.h, json=body, timeout=self.timeout)
            r.raise_for_status()
            d = r.json()
            self.last_decision_id = d["decision_id"]
            return d["choice"]
        except Exception:
            self.last_decision_id = None
            return default

    def report(self, name, id, result, cost=None):
        """What happened, in the decision's result type: "yes"/"no", an amount such as 29.00, or a number.
        For money with a cost: what the customer paid (cost here overrides the setup cost for this sale).
        Send 0 or "no" when nothing happened (no sale). Never raises."""
        body = {"name": name, "id": str(id), "result": result}
        if cost is not None:
            body["cost"] = cost
        try:
            requests.post(f"{self.base}/v1/outcome", headers=self.h, timeout=2, json=body)
        except Exception:
            pass

    def cancel(self, name, id):
        """The decision was never used (the shopper left first): don't count its silence as "no"."""
        try:
            requests.post(f"{self.base}/v1/cancel", headers=self.h, timeout=2, json={"name": name, "id": str(id)})
        except Exception:
            pass
