"""Let live results pick a fraud-score threshold, separately for small and large orders."""
import sys
sys.path.insert(0, "../clients/python")
from tunedial_client import Tunedial

td = Tunedial()   # free trial key
dial = td.dial("fraud_threshold", 0.5, 0.99, context_size=1)


def decide(order_value_usd, fraud_score):
    decision_id, threshold = td.value(dial, [min(order_value_usd / 500, 1.0)], default=0.8)
    return decision_id, fraud_score < threshold     # True = let the order through


def later(decision_id, let_through, was_fraud):
    if let_through:
        reward = -2.0 if was_fraud else 1.0       # missed fraud costs most
    else:
        reward = 1.0 if was_fraud else -0.5       # a blocked good customer costs a little
    td.report(decision_id, reward)
