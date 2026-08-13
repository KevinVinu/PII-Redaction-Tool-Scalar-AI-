from typing import Literal
from langgraph.graph import StateGraph, START, END
from app.graph.state import RedactionState
from app.graph.nodes import (
    node_parse_and_chunk,
    node_detect_and_resolve,
    node_redact,
    node_verify,
    node_repair,
    node_finalize
)

def should_repair_or_finish(state: RedactionState) -> Literal["repair", "finalize"]:
    """Conditional router based on verification result and repair attempts."""
    v_results = state.get("verification_results", {})
    passed = v_results.get("passed", False)
    repair_count = state.get("repair_count", 0)

    if passed or repair_count >= 2:
        return "finalize"
    return "repair"

def create_redaction_graph() -> StateGraph:
    """Construct the full LangGraph stateful redaction workflow."""
    workflow = StateGraph(RedactionState)

    # Add nodes
    workflow.add_node("parse_and_chunk", node_parse_and_chunk)
    workflow.add_node("detect_and_resolve", node_detect_and_resolve)
    workflow.add_node("redact", node_redact)
    workflow.add_node("verify", node_verify)
    workflow.add_node("repair", node_repair)
    workflow.add_node("finalize", node_finalize)

    # Add sequential edges
    workflow.add_edge(START, "parse_and_chunk")
    workflow.add_edge("parse_and_chunk", "detect_and_resolve")
    workflow.add_edge("detect_and_resolve", "redact")
    workflow.add_edge("redact", "verify")

    # Conditional routing after verification
    workflow.add_conditional_edges(
        "verify",
        should_repair_or_finish,
        {
            "finalize": "finalize",
            "repair": "repair"
        }
    )

    # Edge from repair back to verify
    workflow.add_edge("repair", "verify")
    workflow.add_edge("finalize", END)

    return workflow.compile()
