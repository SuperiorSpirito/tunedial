"""Cancellation offers for Stripe subscriptions: tunedial picks the discount and learns which one keeps you the most money.

    pip install stripe requests
    export STRIPE_KEY=sk_test_...      # a Stripe sandbox key to begin with
    export TUNEDIAL_KEY=td_...         # free, no signup: https://tunedial.gitlab.io/

    python stripe_cancel_offer.py setup     once: makes the coupons in Stripe
    python stripe_cancel_offer.py demo      sandbox only: plays two customers from start to finish
    python stripe_cancel_offer.py report    once a day, from cron: tells tunedial who stayed and what they pay

In your cancel flow, for the signed-in customer's own subscription:

    pct = offer(subscription_id)       they say it costs too much: show "pct% off for 3 months", or no offer if None
    accept(subscription_id)            they take it
    cancel(subscription_id)            they leave anyway

For plans billed every month. MIT licence.
"""
import os
import sys
import time

import requests
import stripe

stripe.api_key = os.environ["STRIPE_KEY"]
TUNEDIAL = os.environ.get("TUNEDIAL_URL", "https://tunedial-production.up.railway.app")
HEADERS = {"X-API-Key": os.environ["TUNEDIAL_KEY"]}

DISCOUNTS = [20, 30, 40, 50]    # percent off. List only what you would be happy to give anyone.
TODAY = 30                      # the one you offer now. It must be in the list.
MONTHS = 3                      # how long the discount lasts
NAME = "cancellation offer"
DAY = 86400


def offer(subscription_id):
    """The percent off to show, or None for no offer. The same customer always gets the same answer."""
    sub = stripe.Subscription.retrieve(subscription_id).to_dict()
    meta = sub["metadata"]
    if "offer_taken" in meta or sub.get("discounts") or not billed_monthly(sub):
        return None                                      # one offer each, and never on top of another discount
    if "offer_pct" in meta:
        return int(meta["offer_pct"])
    note = {"offer_pct": TODAY}
    try:
        r = requests.post(TUNEDIAL + "/v1/decide", headers=HEADERS, timeout=3, json={
            "name": NAME, "id": subscription_id, "goal": "discount", "feedback": "money", "wait_hours": 72,
            "choose": {"percent_off": {"type": "category", "options": DISCOUNTS, "current": TODAY}}})
        r.raise_for_status()
        note = {"offer_pct": r.json()["choice"]["percent_off"], "offer_time": int(time.time())}
    except requests.RequestException as e:               # never keep a customer waiting: show today's offer
        print("tunedial did not answer, showing today's offer:", e, file=sys.stderr)
    stripe.Subscription.modify(subscription_id, metadata=note)
    return note["offer_pct"]


def accept(subscription_id):
    """Puts the discount they were shown on their next invoices."""
    meta = stripe.Subscription.retrieve(subscription_id).to_dict()["metadata"]
    if "offer_pct" in meta and "offer_taken" not in meta:
        stripe.Subscription.modify(subscription_id, discounts=[{"coupon": coupon(meta["offer_pct"])}],
                                   cancel_at_period_end=False, metadata={"offer_taken": "yes"})


def cancel(subscription_id):
    """They keep what they paid for until the period ends."""
    stripe.Subscription.modify(subscription_id, cancel_at_period_end=True)


def report():
    """Run once a day. Looks again at everyone from the last 55 days, so someone who leaves later is corrected."""
    now = time.time()
    for sub in stripe.Subscription.search(query='-metadata["offer_time"]:null', limit=100).auto_paging_iter():
        if DAY <= now - int(sub["metadata"]["offer_time"]) <= 55 * DAY:
            try:
                send_feedback(sub.to_dict())
            except requests.RequestException as e:       # one failure doesn't stop the rest; tomorrow's run tries again
                print(sub["id"], "not sent:", e, file=sys.stderr)


def send_feedback(sub):
    value, meta = kept(sub), sub["metadata"]
    if value is None or meta.get("offer_kept") == str(value):
        return                                           # nothing new since yesterday
    r = requests.post(TUNEDIAL + "/v1/feedback", headers=HEADERS, timeout=10,
                      json={"name": NAME, "id": sub["id"], "feedback": value})
    r.raise_for_status()
    stripe.Subscription.modify(sub["id"], metadata={"offer_kept": str(value)})
    print(sub["id"], f"{meta['offer_pct']}% off", r.json().get("counted"))


def kept(sub):
    """Money kept: what they pay over the offer's months, or what they really paid since the offer if they leave."""
    meta = sub["metadata"]
    if sub["status"] in ("canceled", "unpaid", "incomplete_expired") or sub["cancel_at_period_end"] or sub["cancel_at"]:
        paid = stripe.Invoice.list(subscription=sub["id"], status="paid", created={"gt": int(meta["offer_time"])}, limit=100)
        cents = 0
        for i in paid.auto_paging_iter():
            cents += i["amount_paid"] if i["total_excluding_tax"] is None else i["total_excluding_tax"]
        return round(cents / 100, 2)
    off = int(meta["offer_pct"]) if "offer_taken" in meta else 0
    price = monthly_price(sub)
    return None if price is None else round(MONTHS * price * (1 - off / 100), 2)


def monthly_price(sub):
    total = 0
    for item in sub["items"]["data"]:
        price, every = item["price"], item["price"]["recurring"]
        months = {"month": 1, "year": 12}.get(every["interval"])
        if price["unit_amount"] is None or not months or every["usage_type"] != "licensed":
            return None                                  # weekly, tiered or metered: no single monthly price
        total += price["unit_amount"] * item["quantity"] / (months * every["interval_count"])
    return total / 100


def billed_monthly(sub):
    every = [i["price"]["recurring"] for i in sub["items"]["data"]]
    return monthly_price(sub) is not None and all(e["interval"] == "month" and e["interval_count"] == 1 for e in every)


def coupon(pct):
    return f"stay-{pct}-{MONTHS}m"


def setup():
    for pct in DISCOUNTS:
        try:
            stripe.Coupon.create(id=coupon(pct), name=f"{pct}% off for {MONTHS} months", percent_off=pct,
                                 duration="repeating", duration_in_months=MONTHS)
            print("made", coupon(pct))
        except stripe.InvalidRequestError as e:
            if e.code != "resource_already_exists":
                raise
            print("already there:", coupon(pct))


def demo():
    if "_test_" not in stripe.api_key:
        sys.exit("The demo makes customers, so it only runs with a sandbox key (sk_test_...).")
    global NAME
    NAME = "cancellation offer demo"                     # apart from your real one, so nothing is learned from the demo
    setup()
    price = stripe.Price.create(currency="usd", unit_amount=5000, recurring={"interval": "month"},
                                product_data={"name": "Demo plan"})
    for who, decide in (("Ann takes the offer", accept), ("Ben leaves anyway", cancel)):
        customer = stripe.Customer.create(name=who.split()[0], payment_method="pm_card_visa",
                                          invoice_settings={"default_payment_method": "pm_card_visa"})
        sub = stripe.Subscription.create(customer=customer["id"], items=[{"price": price["id"]}])["id"]
        print(f"\n{who}. tunedial picks {offer(sub)}% off.")
        decide(sub)
        send_feedback(stripe.Subscription.retrieve(sub).to_dict())     # in real use, report() does this a day later
    r = requests.get(TUNEDIAL + "/v1/dials/" + NAME, headers=HEADERS, timeout=10).json()
    print(f"\ntunedial has feedback for {r['feedback_received']} offers. Both customers are in your Stripe sandbox.")


if __name__ == "__main__":
    {"setup": setup, "demo": demo, "report": report}[sys.argv[1] if len(sys.argv) > 1 else "report"]()
