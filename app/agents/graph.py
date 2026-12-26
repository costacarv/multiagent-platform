# app/agents/graph.py
import os
import json
import time
from typing import TypedDict, Dict, Any, List
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END

from app.agents.tools import evaluate_financial_health, search_regulatory_policies


class DueDiligenceState(TypedDict):
    company_name: str
    request_context: str
    financial_data: Dict[str, float]
    financial_report: str
    regulatory_report: str
    final_verdict: str
    next_step: str
    iteration_count: int
    execution_trace: List[Dict[str, Any]]


def _get_llm() -> ChatGroq:
    return ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0.1,
        api_key=os.getenv("GROQ_API_KEY")
    )


def supervisor_node(state: DueDiligenceState) -> Dict[str, Any]:
    """Supervisor Agent: decides which specialist to invoke or whether to consolidate."""
    start = time.time()
    iterations = state.get("iteration_count", 0) + 1
    has_financials = bool(state.get("financial_data"))
    fin_done = bool(state.get("financial_report"))
    reg_done = bool(state.get("regulatory_report"))

    # Deterministic state-based routing to ensure predictability and zero loops
    if iterations > 5:
        decision = "compliance_reviewer"
        reason = "Iteration limit reached; routing to final consolidation."
    elif has_financials and not fin_done:
        decision = "financial_analyst"
        reason = "Financial data detected; invoking Financial Analyst."
    elif not reg_done:
        decision = "regulatory_researcher"
        reason = "Regulatory risk check required; invoking Regulatory Researcher."
    else:
        decision = "compliance_reviewer"
        reason = "Financial and regulatory analyses completed; routing to Final Audit."

    trace = list(state.get("execution_trace", []))
    trace.append({
        "agent": "Supervisor (Router)",
        "action": f"Routed to -> {decision}",
        "details": reason,
        "latency_ms": round((time.time() - start) * 1000, 2)
    })

    return {
        "next_step": decision,
        "iteration_count": iterations,
        "execution_trace": trace
    }


def financial_analyst_node(state: DueDiligenceState) -> Dict[str, Any]:
    """Financial Analyst Agent: executes quantitative tools and interprets risks."""
    start = time.time()
    metrics = evaluate_financial_health(state.get("financial_data", {}))
    llm = _get_llm()

    prompt = (
        f"Company analyzed: {state['company_name']}\n"
        f"Transaction context: {state['request_context']}\n"
        f"Metrics calculated via tool: {json.dumps(metrics, ensure_ascii=False)}\n\n"
        "Write an objective technical assessment (maximum 2 paragraphs) evaluating financial health and risk flags."
    )

    response = llm.invoke([
        SystemMessage(content="You are a Senior Financial Analyst specializing in Due Diligence and M&A."),
        HumanMessage(content=prompt)
    ])

    trace = list(state.get("execution_trace", []))
    trace.append({
        "agent": "Financial Analyst",
        "action": "Executed evaluate_financial_health() + LLM Analysis",
        "details": f"Flags identified: {len(metrics['quantitative_flags'])}",
        "latency_ms": round((time.time() - start) * 1000, 2)
    })

    return {
        "financial_report": response.content,
        "execution_trace": trace
    }


def regulatory_researcher_node(state: DueDiligenceState) -> Dict[str, Any]:
    """Regulatory Researcher Agent: queries the regulatory knowledge base and evaluates legal exposure."""
    start = time.time()
    query_text = f"{state['company_name']} {state['request_context']}"
    policies = search_regulatory_policies(query_text)
    llm = _get_llm()

    prompt = (
        f"Company analyzed: {state['company_name']}\n"
        f"Transaction context: {state['request_context']}\n"
        f"Applicable regulations retrieved: {json.dumps(policies, ensure_ascii=False)}\n\n"
        "Assess the applicable regulatory and legal risks in up to 2 objective paragraphs."
    )

    response = llm.invoke([
        SystemMessage(content="You are a Corporate Regulatory and Legal Specialist."),
        HumanMessage(content=prompt)
    ])

    trace = list(state.get("execution_trace", []))
    trace.append({
        "agent": "Regulatory Researcher",
        "action": "Executed search_regulatory_policies() + LLM Analysis",
        "details": f"{len(policies)} regulations retrieved",
        "latency_ms": round((time.time() - start) * 1000, 2)
    })

    return {
        "regulatory_report": response.content,
        "execution_trace": trace
    }


def compliance_reviewer_node(state: DueDiligenceState) -> Dict[str, Any]:
    """Compliance Reviewer Agent: audits prior reports and issues the final verdict."""
    start = time.time()
    llm = _get_llm()

    fin_section = state.get("financial_report") or "No financial data was submitted for calculation."
    reg_section = state.get("regulatory_report") or "No regulatory analysis available."

    prompt = (
        f"Company: {state['company_name']}\n"
        f"Transaction: {state['request_context']}\n\n"
        f"--- FINANCIAL ASSESSMENT ---\n{fin_section}\n\n"
        f"--- REGULATORY ASSESSMENT ---\n{reg_section}\n\n"
        "Consolidate an Executive Due Diligence Report containing:\n"
        "1. Overall Risk Rating (LOW, MEDIUM, or HIGH)\n"
        "2. Summary of Key Risks\n"
        "3. Mitigation Recommendations prior to contract signing."
    )

    response = llm.invoke([
        SystemMessage(
            content=(
                "You are the Chief Compliance and Risk Officer. "
                "Be rigorous, impartial, and rely strictly on the provided assessments."
            )
        ),
        HumanMessage(content=prompt)
    ])

    trace = list(state.get("execution_trace", []))
    trace.append({
        "agent": "Compliance Reviewer",
        "action": "Consolidated assessments and issued final verdict",
        "details": "Consistency audit completed",
        "latency_ms": round((time.time() - start) * 1000, 2)
    })

    return {
        "final_verdict": response.content,
        "execution_trace": trace
    }


def build_due_diligence_graph():
    workflow = StateGraph(DueDiligenceState)

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("financial_analyst", financial_analyst_node)
    workflow.add_node("regulatory_researcher", regulatory_researcher_node)
    workflow.add_node("compliance_reviewer", compliance_reviewer_node)

    workflow.set_entry_point("supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        lambda state: state["next_step"],
        {
            "financial_analyst": "financial_analyst",
            "regulatory_researcher": "regulatory_researcher",
            "compliance_reviewer": "compliance_reviewer"
        }
    )

    workflow.add_edge("financial_analyst", "supervisor")
    workflow.add_edge("regulatory_researcher", "supervisor")
    workflow.add_edge("compliance_reviewer", END)

    return workflow.compile()


due_diligence_app = build_due_diligence_graph()