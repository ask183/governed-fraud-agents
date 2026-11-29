"""Signal agent: deterministic, cheap and auditable. No LLM here."""
HIGH_RISK_CATEGORIES = {"crypto", "gift_cards", "wire_transfer"}


def score(txn: dict) -> float:
    s = 0.0
    if txn["amount"] > 5000:
        s += 0.4
    elif txn["amount"] > 1000:
        s += 0.15
    if txn["country"] != txn["home_country"]:
        s += 0.3
    if txn["merchant_category"] in HIGH_RISK_CATEGORIES:
        s += 0.3
    if txn.get("txns_last_hour", 0) >= 5:
        s += 0.2
    return round(min(s, 1.0), 2)
