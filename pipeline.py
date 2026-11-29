"""Supervisor: deterministic first, policy check, then RAG + LLM only for ambiguous cases."""
import os
import time
from pathlib import Path

import yaml

import adjudicator
import policy_client
import retrieval
import signals
from telemetry import setup_tracing

CLEAN_THRESHOLD = float(os.getenv("CLEAN_THRESHOLD", "0.3"))
REGISTRY = {a["name"]: a for a in yaml.safe_load(
    (Path(__file__).parent / "registry" / "agents.yaml").read_text())["agents"]}
MODEL_REGION = os.getenv("MODEL_REGION", "us")
tracer = setup_tracing()


def _agent_span(name: str):
    span = tracer.start_as_current_span(f"agent.{name}")
    return span


def decide(txn: dict, history: list[dict] | None = None) -> dict:
    t0 = time.perf_counter()
    with tracer.start_as_current_span("fraud.decide") as root:
        root.set_attribute("txn.id", txn["id"])

        with _agent_span("signal") as s:
            s.set_attribute("agent.version", REGISTRY["signal-agent"]["version"])
            score = signals.score(txn)
            s.set_attribute("signal.score", score)

        if score < CLEAN_THRESHOLD:
            root.set_attribute("route", "deterministic")
            return _result(txn, "ALLOW", score, "deterministic", "clean on rules", {}, t0, root)

        root.set_attribute("route", "llm")
        with tracer.start_as_current_span("policy.check") as p:
            allowed, reasons = policy_client.check({
                "agent": "adjudication-agent", "model": REGISTRY["adjudication-agent"]["model"],
                "data_class": "PII", "data_region": txn.get("data_region", "us"),
                "model_region": MODEL_REGION})
            p.set_attribute("policy.allow", allowed)
            p.set_attribute("policy.reasons", reasons)
        if not allowed:
            return _result(txn, "REVIEW", score, "policy_denied", "; ".join(reasons), {}, t0, root)

        with _agent_span("rag_retrieval") as r:
            r.set_attribute("agent.version", REGISTRY["rag-retrieval-agent"]["version"])
            context = retrieval.retrieve_context(txn, history)
            r.set_attribute("retrieval.snippets", len(context))

        with _agent_span("adjudication") as a:
            a.set_attribute("agent.version", REGISTRY["adjudication-agent"]["version"])
            decision, usage = adjudicator.adjudicate(txn, score, context)
            a.set_attribute("gen_ai.request.model", usage["model"])
            a.set_attribute("gen_ai.usage.input_tokens", usage["input_tokens"])
            a.set_attribute("gen_ai.usage.output_tokens", usage["output_tokens"])
            a.set_attribute("app.llm.cost_usd", usage["cost_usd"])
            a.set_attribute("decision", decision.decision)
        return _result(txn, decision.decision, score, "llm", decision.rationale, usage, t0, root)


def _result(txn, decision, score, route, rationale, usage, t0, root):
    root.set_attribute("decision", decision)
    return {"id": txn["id"], "decision": decision, "score": score, "route": route,
            "rationale": rationale, "cost_usd": usage.get("cost_usd", 0.0),
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
