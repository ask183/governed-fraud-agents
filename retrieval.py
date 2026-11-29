"""RAG retrieval agent (simplified). Swap this for the real vector store from the original pipeline."""
POLICY_SNIPPETS = {
    "crypto": "Crypto purchases over $1,000 from a new device require step-up verification.",
    "gift_cards": "Bulk gift card purchases are a common account-takeover cash-out pattern.",
    "wire_transfer": "International wires to first-time payees are held for review.",
    "default": "Cross-border card use is normal for travelers; check travel history first.",
}


def retrieve_context(txn: dict, history: list[dict] | None = None, k: int = 3) -> list[str]:
    snippets = [POLICY_SNIPPETS.get(txn["merchant_category"], POLICY_SNIPPETS["default"])]
    similar = [h for h in (history or []) if h["merchant_category"] == txn["merchant_category"]
               and abs(h["amount"] - txn["amount"]) < 0.5 * txn["amount"]][:k]
    for h in similar:
        snippets.append(f"Past case {h['id']}: ${h['amount']:.0f} {h['merchant_category']} in "
                        f"{h['country']} was {'fraud' if h['label'] else 'legitimate'}.")
    return snippets
