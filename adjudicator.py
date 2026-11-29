"""LLM adjudication agent. Output is validated against a schema; anything invalid goes to REVIEW.

Set ANTHROPIC_API_KEY and CLAUDE_MODEL to use Claude. With MOCK_LLM=1 (or no key) a stub
answers instead, which is only for testing the wiring: its results mean nothing.
"""
import json
import os
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

PRICE_IN = float(os.getenv("PRICE_PER_MTOK_IN", "3.0"))    # USD per million input tokens
PRICE_OUT = float(os.getenv("PRICE_PER_MTOK_OUT", "15.0"))  # USD per million output tokens

SYSTEM = ("You are a fraud adjudication agent for a bank. Given a transaction, a rule score and "
          "retrieved context, reply with JSON only: "
          '{"decision": "ALLOW"|"REVIEW"|"BLOCK", "confidence": 0-1, "rationale": "<one sentence>"}')


class Decision(BaseModel):
    decision: Literal["ALLOW", "REVIEW", "BLOCK"]
    confidence: float = Field(ge=0, le=1)
    rationale: str


def _fallback(reason: str) -> Decision:
    return Decision(decision="REVIEW", confidence=0.0, rationale=reason)


def adjudicate(txn: dict, score: float, context: list[str]) -> tuple[Decision, dict]:
    if os.getenv("MOCK_LLM") == "1" or not os.getenv("ANTHROPIC_API_KEY"):
        d = "BLOCK" if score >= 0.7 else "REVIEW" if score >= 0.45 else "ALLOW"
        return Decision(decision=d, confidence=0.5, rationale="mock adjudicator"), \
            {"model": "mock", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}

    import anthropic
    client = anthropic.Anthropic()
    model = os.environ["CLAUDE_MODEL"]
    prompt = json.dumps({"transaction": txn, "rule_score": score, "context": context})
    resp = client.messages.create(model=model, max_tokens=300, system=SYSTEM,
                                  messages=[{"role": "user", "content": prompt}])
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        decision = Decision.model_validate_json(text)
    except ValidationError:
        decision = _fallback("Invalid model output; routed to human review")
    usage = {"model": model, "input_tokens": resp.usage.input_tokens,
             "output_tokens": resp.usage.output_tokens}
    usage["cost_usd"] = (usage["input_tokens"] * PRICE_IN + usage["output_tokens"] * PRICE_OUT) / 1e6
    return decision, usage
