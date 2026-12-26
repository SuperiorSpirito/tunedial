"""Let real orders pick the discount for each cart: tunedial aims for the most profit, not the most sales.

It starts from the discount you give today ("current") and tries the ones next to it, so trying costs little.
"""
import sys
sys.path.insert(0, "../clients/python")
from tunedial_client import Tunedial

td = Tunedial()   # free trial key; save td.api_key and pass it next time
DISCOUNT = dict(choose={"discount_pct": {"type": "category", "options": [0, 5, 10, 15, 20], "current": 10}},
                feedback="money", cost=18.00)   # what one sale costs you: item, shipping, fees


def discount_for(cart_id, cart_value_usd, returning_customer):
    situation = [min(cart_value_usd / 200, 1.0), 1.0 if returning_customer else 0.0]
    choice = td.ask("checkout discount", id=cart_id, situation=situation, default={"discount_pct": 10}, **DISCOUNT)
    return choice["discount_pct"]


def order_paid(cart_id, paid_usd):
    td.feedback("checkout discount", cart_id, paid_usd)   # what the customer paid; tunedial takes the cost off


def order_refunded(cart_id):
    td.feedback("checkout discount", cart_id, 0)   # the newer feedback replaces the earlier one


def cart_abandoned(cart_id):
    td.feedback("checkout discount", cart_id, 0)   # or say nothing: after 24 hours it counts as no sale
