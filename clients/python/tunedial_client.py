"""Minimal tunedial client: ask for a value, use it, report how it went.

    from tunedial_client import Tunedial
    td = Tunedial()                     # creates a free trial key; or Tunedial(api_key="td_...")
    dial = td.dial("timeout_s", 0.5, 60)
    decision_id, timeout = td.value(dial, default=10)
    ...
    td.report(decision_id, reward)      # higher is better, any time later

If tunedial cannot be reached, value() returns your default and report() does nothing, so your code never waits.
Docs: https://tunedial-production.up.railway.app/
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

    def dial(self, name, min_value=None, max_value=None, context_size=0, options=None, log_scale=False):
        """Declare a decision once. Same name returns the same dial. Returns its dial_id."""
        body = {"name": name, "context_size": context_size}
        if options is not None:
            body["options"] = list(options)
        else:
            body.update(min_value=min_value, max_value=max_value, log_scale=log_scale)
        r = requests.post(f"{self.base}/v1/dials", headers=self.h, json=body, timeout=10)
        r.raise_for_status()
        return r.json()["dial_id"]

    def value(self, dial_id, context=(), default=None):
        """Value (or option) to use now, and a decision_id. Falls back to (None, default) on any failure."""
        try:
            r = requests.post(f"{self.base}/v1/decide", headers=self.h,
                              json={"dial_id": dial_id, "context": list(context)}, timeout=self.timeout)
            r.raise_for_status()
            d = r.json()
            return d["decision_id"], d.get("value", d.get("values", d.get("option")))
        except Exception:
            return None, default

    def report(self, decision_id, reward):
        """Report how the value worked: one number, higher is better. Safe to call with decision_id None."""
        if not decision_id:
            return
        try:
            requests.post(f"{self.base}/v1/outcome", headers=self.h,
                          json={"decision_id": decision_id, "reward": float(reward)}, timeout=2)
        except Exception:
            pass
