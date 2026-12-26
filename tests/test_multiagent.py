from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.api.main import app
from app.agents.tools import evaluate_financial_health, search_regulatory_policies

client = TestClient(app)
HEADERS = {"X-API-Key": "mock_api_key_for_ci"}


def test_financial_health_tool_flags():
    """Validate deterministic calculations and financial risk flag generation."""
    risky_data = {
        "annual_revenue": 10000000.0,
        "ebitda": 800000.0,             # Margin 8% (< 10%)
        "total_debt": 4000000.0,        # Debt/EBITDA = 5.0 (> 3.5)
        "equity": 1500000.0,            # Debt/Equity = 2.67 (> 2.0)
        "current_assets": 900000.0,
        "current_liabilities": 1200000.0  # Current ratio = 0.75 (< 1.0)
    }
    result = evaluate_financial_health(risky_data)

    assert result["ebitda_margin_pct"] == 8.0
    assert result["current_ratio"] == 0.75
    assert len(result["quantitative_flags"]) == 4


def test_regulatory_policies_tool():
    """Validate regulatory policy retrieval by keywords."""
    policies = search_regulatory_policies(
        "Company processes personal data under LGPD and participates in public bidding"
    )
    assert any("LGPD" in p for p in policies)
    assert any("Anti-Corruption" in p for p in policies)


def test_analyze_unauthorized():
    """Block requests without a valid X-API-Key."""
    response = client.post(
        "/analyze",
        json={"company_name": "Test Company", "request_context": "Corporate risk analysis."}
    )
    assert response.status_code == 401


@patch("app.agents.graph._get_llm")
def test_multiagent_full_flow_with_financials(mock_get_llm):
    """Test the full flow: Supervisor -> Financial -> Regulatory -> Compliance."""
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Mocked technical assessment.")
    mock_get_llm.return_value = mock_llm

    payload = {
        "company_name": "Alpha Tech S.A.",
        "request_context": "Corporate acquisition involving an LGPD-regulated database.",
        "financial_data": {
            "annual_revenue": 5000000.0,
            "ebitda": 1000000.0,
            "total_debt": 1000000.0,
            "equity": 2500000.0,
            "current_assets": 1500000.0,
            "current_liabilities": 1000000.0
        }
    }

    response = client.post("/analyze", json=payload, headers=HEADERS)
    assert response.status_code == 200

    data = response.json()
    agents_executed = [step["agent"] for step in data["execution_trace"]]

    assert "Financial Analyst" in agents_executed
    assert "Regulatory Researcher" in agents_executed
    assert "Compliance Reviewer" in agents_executed
    assert data["final_verdict"] == "Mocked technical assessment."


@patch("app.agents.graph._get_llm")
def test_multiagent_skips_financial_when_empty(mock_get_llm):
    """Test dynamic routing skipping the Financial Analyst when no balance sheet is provided."""
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Regulatory and compliance assessment.")
    mock_get_llm.return_value = mock_llm

    payload = {
        "company_name": "Beta Services Ltd.",
        "request_context": "Audit of public contracts and anti-corruption compliance."
    }

    response = client.post("/analyze", json=payload, headers=HEADERS)
    assert response.status_code == 200

    agents_executed = [step["agent"] for step in response.json()["execution_trace"]]
    assert "Financial Analyst" not in agents_executed
    assert "Regulatory Researcher" in agents_executed
    assert "Compliance Reviewer" in agents_executed