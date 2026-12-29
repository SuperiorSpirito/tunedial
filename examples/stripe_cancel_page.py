"""The same in a web page: a small Flask app with the reason, the offer and the goodbye. Put these three routes behind your
own sign-in and form protection. pip install flask, then: SUBSCRIPTION=sub_... flask --app stripe_cancel_page run"""
import os

from flask import Flask, request

from stripe_cancel_offer import MONTHS, accept, cancel, offer

app = Flask(__name__)
PAGE = "<!doctype html><meta name=viewport content='width=device-width'><title>Cancel</title>"


def my_subscription():
    """Replace this: look up the signed-in customer's subscription. Never take it from the page or the address."""
    return os.environ["SUBSCRIPTION"]


@app.get("/cancel")
def why():
    return PAGE + """<h1>Why are you leaving?</h1><form method=post action=/cancel>
        <p><label><input type=radio name=reason value=price required> It costs too much</label>
        <p><label><input type=radio name=reason value=other> Something else</label>
        <p><button>Continue</button></form>"""


@app.post("/cancel")
def show_offer():
    pct = offer(my_subscription()) if request.form.get("reason") == "price" else None
    if pct is None:
        return leave()
    return PAGE + f"""<h1>Stay for {pct}% less?</h1><p>You pay {pct}% less for the next {MONTHS} months.</p>
        <form method=post action=/cancel/stay><button>Keep my plan at {pct}% off</button></form>
        <form method=post action=/cancel/leave><button>Cancel my plan</button></form>"""


@app.post("/cancel/stay")
def stay():
    accept(my_subscription())
    return PAGE + "<h1>Done. Your discount starts with your next bill.</h1>"


@app.post("/cancel/leave")
def leave():
    cancel(my_subscription())
    return PAGE + "<h1>Cancelled. You can use your plan until the period you paid for ends.</h1>"
