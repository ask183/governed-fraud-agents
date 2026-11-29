# Governed fraud agents

A multi-agent fraud pipeline that runs the way an enterprise agent platform expects:
agents exposed over **MCP**, a **policy check (OPA/Rego)** before any data reaches an LLM,
**OpenTelemetry** spans for every step, a **versioned agent registry**, and an **eval** that
reports the numbers that matter.

```
Transaction -> Signal agent (rules) -> clean? -> ALLOW (no LLM call)
                                     -> ambiguous -> OPA policy check -> RAG retrieval -> LLM adjudication
                                                                                       -> ALLOW / REVIEW / BLOCK + rationale
```

## Run it

```bash
pip install -r requirements.txt
python data/make_synthetic.py                        # synthetic labeled set (replace with real data)

# 1. Policy engine (Docker, or the opa binary: opa run --server policy/agent_authz.rego)
docker run -d -p 8181:8181 -v "$PWD/policy:/policy" openpolicyagent/opa run --server /policy/agent_authz.rego
opa test policy/ -v                                  # 3 policy unit tests

# 2. Eval (mock LLM first, then real)
MOCK_LLM=1 python eval.py
ANTHROPIC_API_KEY=... CLAUDE_MODEL=<model id> python eval.py

# 3. Traces in Jaeger: open http://localhost:16686
docker run -d -p 16686:16686 -p 4318:4318 jaegertracing/all-in-one
TRACE_EXPORT=otlp MOCK_LLM=1 python eval.py          # or TRACE_EXPORT=console to print spans

# 4. MCP server
python mcp_server.py           # stdio: add to Claude Desktop, or test with the MCP Inspector
python mcp_server.py http      # Streamable HTTP at http://localhost:8000/mcp
npx @modelcontextprotocol/inspector
```

## Design choices

| Choice | Why |
| --- | --- |
| Deterministic first, LLM only for ambiguous cases | Cheaper, faster and auditable; the LLM handles the long tail |
| OPA check before the LLM call, failing closed | Policy as code, versioned and tested apart from agent code; if OPA is down, cases go to REVIEW |
| Schema-validated LLM output | Invalid output never becomes ALLOW; it falls back to human review |
| Agent versions on every span | Any decision can be traced to the exact agent versions that made it |
| Registry in `registry/agents.yaml` | Owner, version, schemas, tools and data classes per agent, for discovery and review |

## Files

`signals.py` rule agent · `retrieval.py` RAG agent (simplified) · `adjudicator.py` LLM agent ·
`pipeline.py` supervisor · `policy_client.py` OPA client · `policy/` Rego + tests ·
`telemetry.py` OpenTelemetry · `mcp_server.py` MCP tools · `registry/agents.yaml` · `eval.py`

The bundled data is synthetic. Numbers from it only prove the wiring works.
