"""Pick the cheapest AI model that still does the job, per kind of request.

The feedback is money: what a good answer is worth to you minus what the call cost, so tunedial weighs quality
against price. (For quality alone, use feedback="yes_no" and send "yes" or "no".) To keep answers fast as well, add
limits={"seconds": {"max": 2}} to the setup and send measures={"seconds": ...} with the feedback.
"""
import sys
sys.path.insert(0, "../clients/python")
from tunedial_client import Tunedial

td = Tunedial()   # free trial key; save td.api_key and pass it next time
GOOD_ANSWER_WORTH = 0.05                                               # dollars
COST = {"small-model": 0.0004, "medium-model": 0.002, "large-model": 0.01}   # dollars per call
MODEL = dict(choose={"model": {"type": "category", "options": list(COST), "current": "large-model"}},
             feedback="money", wait_hours=0)


def choose(request_id, question: str):
    long_question = 1.0 if len(question) > 500 else 0.0
    return td.ask("answer model", id=request_id, situation=[long_question], default={"model": "large-model"},
                  **MODEL)["model"]


def graded(request_id, model, accepted: bool):
    td.feedback("answer model", request_id, (GOOD_ANSWER_WORTH if accepted else 0.0) - COST[model])
