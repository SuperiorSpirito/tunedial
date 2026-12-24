"""Pick the cheapest model that still does the job, per kind of request."""
import sys
sys.path.insert(0, "../clients/python")
from tunedial_client import Tunedial

MODELS = ["small-model", "medium-model", "large-model"]
COST = {"small-model": 0.1, "medium-model": 0.3, "large-model": 1.0}   # relative cost per call

td = Tunedial()
dial = td.dial("answer_model", options=MODELS, context_size=1)


def choose(question: str):
    long_question = 1.0 if len(question) > 500 else 0.0
    return td.value(dial, [long_question], default="large-model")


def graded(decision_id, model, passed: bool):
    td.report(decision_id, (1.0 if passed else 0.0) - 0.3 * COST[model])
