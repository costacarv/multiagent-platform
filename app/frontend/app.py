# app/frontend/app.py
import os
import json
import logging
import requests
import streamlit as st

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Multi-Agent Due Diligence",
    page_icon="🏢",
    layout="wide"
)

API_URL = os.getenv("API_URL", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "")

st.title("🏢 Enterprise Multi-Agent Risk Platform — v2.0 (CI/CD)")
st.caption("LangGraph Orchestration • Supervisor + Financial Analyst + Regulatory Researcher + Compliance Reviewer")

with st.form("due_diligence_form"):
    col1, col2 = st.columns([1, 1])

    with col1:
        company_name = st.text_input("Target Company Name", value="NovaTech Payments S.A.")
        request_context = st.text_area(
            "Analysis Scope / Transaction Context",
            value=(
                "Acquisition of a 60% equity stake. The company operates a digital credit platform "
                "with a large customer database and plans to expand contracts with government agencies."
            ),
            height=140
        )

    with col2:
        default_financials = {
            "annual_revenue": 18000000.0,
            "ebitda": 1500000.0,
            "total_debt": 7200000.0,
            "equity": 3000000.0,
            "current_assets": 2100000.0,
            "current_liabilities": 2500000.0
        }
        financial_input = st.text_area(
            "Financial Indicators (optional JSON)",
            value=json.dumps(default_financials, indent=2),
            height=195
        )

    submitted = st.form_submit_button("🚀 Start Multi-Agent Analysis", use_container_width=True)

if submitted:
    try:
        financial_data = json.loads(financial_input) if financial_input.strip() else {}
    except json.JSONDecodeError:
        st.error("⚠️ The financial indicators field does not contain valid JSON.")
        st.stop()

    with st.spinner("Agents collaborating on risk analysis..."):
        try:
            response = requests.post(
                f"{API_URL}/analyze",
                json={
                    "company_name": company_name,
                    "request_context": request_context,
                    "financial_data": financial_data
                },
                headers={"X-API-Key": API_KEY},
                timeout=45
            )

            if response.status_code == 200:
                data = response.json()

                st.subheader("📋 Consolidated Executive Verdict (Compliance Reviewer)")
                st.markdown(data["final_verdict"])

                st.divider()
                col_fin, col_reg = st.columns(2)
                with col_fin:
                    st.subheader("📊 Financial Assessment")
                    st.info(data["financial_report"] or "Not applicable.")
                with col_reg:
                    st.subheader("⚖️ Regulatory Assessment")
                    st.info(data["regulatory_report"] or "Not applicable.")

                st.divider()
                st.subheader("🔍 Orchestration Traceability (Execution Trace)")
                for idx, step in enumerate(data.get("execution_trace", []), 1):
                    st.markdown(
                        f"**Step {idx} — `{step['agent']}`** ({step['latency_ms']} ms): "
                        f"{step['action']} — *{step['details']}*"
                    )
            else:
                logger.error(f"HTTP error {response.status_code}: {response.text}")
                st.error("⚠️ Unable to complete the analysis at this time. Please check the logs.")

        except requests.exceptions.RequestException as e:
            logger.error(f"API communication failure: {e}")
            st.error("⚠️ Service temporarily unavailable. Please try again shortly.")