"""Exposes the pipeline's agents as MCP tools, so any MCP-capable client or gateway can call them.

Run:  python mcp_server.py                     (stdio, for Claude Desktop or the MCP Inspector)
      python mcp_server.py http                (Streamable HTTP on http://localhost:8000/mcp)
Inspect: npx @modelcontextprotocol/inspector   (then connect to either transport)
"""
import sys

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as MCPServer

import pipeline
import signals

mcp = MCPServer("fraud-agents")


@mcp.tool()
def score_transaction(amount: float, merchant_category: str, country: str,
                      home_country: str, txns_last_hour: int = 0) -> dict:
    """Deterministic fraud risk score (0-1) from rules. No LLM call."""
    txn = dict(amount=amount, merchant_category=merchant_category, country=country,
               home_country=home_country, txns_last_hour=txns_last_hour)
    return {"score": signals.score(txn),
            "agent_version": pipeline.REGISTRY["signal-agent"]["version"]}


@mcp.tool()
def decide_transaction(txn_id: str, amount: float, merchant_category: str, country: str,
                       home_country: str, txns_last_hour: int = 0, data_region: str = "us") -> dict:
    """Full decision: rules first, policy check, then RAG + LLM adjudication only if ambiguous.
    Returns ALLOW, REVIEW or BLOCK with the route taken and a rationale."""
    txn = dict(id=txn_id, amount=amount, merchant_category=merchant_category, country=country,
               home_country=home_country, txns_last_hour=txns_last_hour, data_region=data_region)
    return pipeline.decide(txn)


if __name__ == "__main__":
    mcp.run("streamable-http" if sys.argv[1:] == ["http"] else "stdio")
