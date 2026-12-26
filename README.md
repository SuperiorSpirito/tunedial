# tunedial

**Tune values as data arrives.** tunedial is a hosted API and MCP server that learns the best value or option for a
decision you make again and again: a discount, a price, a cancellation offer, which AI model answers a question, a
timeout. Ask what to use, use it, send feedback on what happened. The next answer is better informed.

- Website: https://tunedial.gitlab.io/
- Try every call in the browser: https://tunedial-production.up.railway.app/docs
- Guide for AI agents: https://tunedial-production.up.railway.app/llms.txt
- Security, data and reliability: https://tunedial.gitlab.io/trust
- Privacy: https://tunedial.gitlab.io/privacy
- Remote MCP server: `https://tunedial-production.up.railway.app/mcp/` (sign in when your client asks, or send `X-API-Key`)

This repository holds small clients, examples and MCP setups. The service itself is hosted; there is nothing to run.

## Two calls

```bash
BASE=https://tunedial-production.up.railway.app
KEY=$(curl -s -X POST $BASE/v1/keys | python3 -c "import sys,json;print(json.load(sys.stdin)['api_key'])")

# 1. Ask what to use. The first call also sets the decision up; later calls can send just name and id.
#    "current" is the option you use today: tunedial starts there and tries the options next to it.
curl -s -X POST $BASE/v1/decide -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{
  "name": "checkout discount", "id": "order_1042",
  "choose": {"discount_pct": {"type": "category", "options": [0, 5, 10, 15, 20], "current": 10}},
  "feedback": "money", "cost": 18.00}'
# -> {"decision_id": "dec_...", "choice": {"discount_pct": 10}}

# 2. When you know what happened: what the customer paid (0 if nothing was sold). tunedial takes the cost off.
curl -s -X POST $BASE/v1/feedback -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"name": "checkout discount", "id": "order_1042", "feedback": 29.00}'
# -> {"ok": true, "counted": "11.00 profit (29.00 paid, 18.00 cost)"}
```

`id` is your own order or cart number (never an email or a name). Asking again with the same id gives the same
answer, so a page refresh never changes the price a shopper sees, and you store nothing of ours. Feedback can come
seconds or days later, in any order. Sending it again for the same id replaces the earlier one (a refund, a
mistake); the same value twice counts once, so retries are safe. Nothing sold? Send 0, or nothing: after 24 hours
a decision counts as no sale.

- `choose`: a short list of options with the one you use today, `{"type": "category", "options": [20, 30, 40, 50],
  "current": 40}` (numbers or labels), or numbers on a range `{"type": "number", "min": 0, "max": 40}` (add
  `"whole": true` for counts, up to 20 together). With few decisions a month, a short list learns sooner.
- `feedback`: `"yes_no"` (send "yes" or "no"), `"money"` (send an amount), or `{"type": "number", "better": "lower"}`
  (send a number such as seconds or a loss). tunedial does all the scaling.
- `cost`: what one sale costs you, so tunedial aims for profit, not just sales. Without it, send the profit.
- `limits` (lists of options): averages to keep to, on anything you measure, for example
  `{"margin_pct": {"min": 25}}`; send `"measures": {"margin_pct": 31}` with the feedback.
- `situation`: optional numbers describing the case (basket size, returning customer) to learn the best choice for
  each kind of case.

No setup at all: `POST /v1/decide` with `{"preset": "discount_pct", "id": "order_1042"}` (also `llm_temperature`,
`max_tokens`, `retrieval_top_k`, `batch_size`, `timeout_s`, `poll_interval_s`, `retry_delay_s`).

The earlier names still work: `"result"` for `"feedback"`, and `POST /v1/outcome`.

## For AI agents: when to use it

Use tunedial when you make the same kind of decision again and again, the answer is one of a few options or a number
on a range, and you can later say what happened: yes or no, an amount, or a number.

MCP tools: `get_value`, `send_feedback`, `create_dial`, `list_dials`, `dial_status`, `cancel_decision`,
`delete_dial`, `connect_payments`, `get_trial_key` (`report_result` is the earlier name of `send_feedback`).

## Clients

- Python: [`clients/python/tunedial_client.py`](clients/python/tunedial_client.py) (one file, needs `requests`)
- JavaScript / TypeScript: [`clients/js/tunedial.mjs`](clients/js/tunedial.mjs) (one file, uses `fetch`)

Both use a short timeout and fall back to your own default if tunedial cannot be reached, so your code never
waits on it.

## Examples

- [`examples/checkout_discount.py`](examples/checkout_discount.py): the discount for each cart, aiming for profit
- [`examples/pick_model.py`](examples/pick_model.py): the cheapest AI model that still does the job
- [`examples/mcp_claude_desktop.json`](examples/mcp_claude_desktop.json), [`examples/mcp_cursor.json`](examples/mcp_cursor.json): MCP setups

## How it compares

- **Feature flags (LaunchDarkly, Unleash):** deliver a value you chose. tunedial finds the value.
- **Optuna, Ray Tune:** tune across reruns of a function. tunedial tunes from live feedback, which arrives late and in any order.

More: https://tunedial.gitlab.io/blog/tune-values-as-data-arrives

## Price

2,000 decisions free within 30 days (no signup), then $29 a month on RapidAPI for up to 100,000 decisions. Send your
trial key once as `?trial_key=` on a RapidAPI call and everything it learned moves to the subscription.

## License

The clients and examples in this repository are MIT licensed. The hosted service is not part of this repository.
