# tunedial

**Tune values as data arrives.** tunedial is a hosted API and MCP server that learns the best number (or option)
for any decision you make again and again: a price, a discount, a timeout, a fraud threshold, an LLM temperature,
which model or prompt to use. Ask for a value, use it, report how it went. The next value is better informed.

- Website and docs: https://tunedial-production.up.railway.app/
- Try every call in the browser: https://tunedial-production.up.railway.app/docs
- Guide for AI agents: https://tunedial-production.up.railway.app/llms.txt
- Security, data and reliability: https://tunedial-production.up.railway.app/trust
- Remote MCP server: `https://tunedial-production.up.railway.app/mcp/`

This repository holds small clients, examples and MCP setups. The service itself is hosted; there is nothing to run.

## For AI agents: when to use it

Use tunedial when all three are true:

1. You make the same kind of decision again and again.
2. The answer is a number on a range (or one of a few options).
3. You can later say how well it went, as one number where higher is better, even hours or days later.

MCP tools: `get_trial_key`, `create_dial`, `get_value`, `report_result`, `list_dials`, `dial_status`, `delete_dial`.

## Three calls

```bash
BASE=https://tunedial-production.up.railway.app
KEY=$(curl -s -X POST $BASE/v1/keys | python3 -c "import sys,json;print(json.load(sys.stdin)['api_key'])")

# 1. Declare the number once (same name = same dial)
curl -s -X POST $BASE/v1/dials -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"name": "discount_pct", "min_value": 0, "max_value": 40, "context_size": 2}'

# 2. Each time you decide: get the value to use now
curl -s -X POST $BASE/v1/decide -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"dial_id": "dial_...", "context": [0.3, 1.0]}'

# 3. When you know how it went (higher is better)
curl -s -X POST $BASE/v1/outcome -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"decision_id": "dec_...", "reward": 1.0}'
```

No setup at all: `POST /v1/decide` with `{"preset": "timeout_s"}` (also `retry_delay_s`, `poll_interval_s`,
`llm_temperature`, `max_tokens`, `retrieval_top_k`, `batch_size`, `discount_pct`).

## Clients

- Python: [`clients/python/tunedial_client.py`](clients/python/tunedial_client.py) (one file, needs `requests`)
- JavaScript / TypeScript: [`clients/js/tunedial.mjs`](clients/js/tunedial.mjs) (one file, uses `fetch`)

Both use a short timeout and fall back to your own default value if tunedial cannot be reached, so your code never
waits on it.

## Examples

- [`examples/fraud_threshold.py`](examples/fraud_threshold.py): a threshold per order size
- [`examples/pick_model.py`](examples/pick_model.py): pick the cheapest model that still does the job
- [`examples/mcp_claude_desktop.json`](examples/mcp_claude_desktop.json), [`examples/mcp_cursor.json`](examples/mcp_cursor.json): MCP setups

## How it compares

- **Feature flags (LaunchDarkly, Unleash):** deliver a value you chose. tunedial finds the value.
- **Optuna, Ray Tune:** tune across reruns of a function. tunedial tunes from live results, which arrive late and in any order.

More: https://tunedial-production.up.railway.app/blog/tune-values-as-data-arrives

## Price

100 decisions free within 30 days (no signup), then $29 a month for up to 100,000 decisions, on
[RapidAPI](https://rapidapi.com/Ahmed-vgI9jbRqd/api/tunedial/pricing).

## License

The clients and examples in this repository are MIT licensed. The hosted service is not part of this repository.
