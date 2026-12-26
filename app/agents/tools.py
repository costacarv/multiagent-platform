# app/agents/tools.py
import unicodedata
from typing import Dict, Any, List


def _normalize_text(text: str) -> str:
    """Remove accents and convert to lowercase for consistent matching."""
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in nfkd if not unicodedata.combining(char))


def evaluate_financial_health(financials: Dict[str, float]) -> Dict[str, Any]:
    """Calculate liquidity, leverage, and operating margin indicators."""
    revenue = financials.get("annual_revenue", 0.0)
    ebitda = financials.get("ebitda", 0.0)
    total_debt = financials.get("total_debt", 0.0)
    equity = financials.get("equity", 1.0) or 1.0
    current_assets = financials.get("current_assets", 0.0)
    current_liabilities = financials.get("current_liabilities", 1.0) or 1.0

    ebitda_margin = round((ebitda / revenue) * 100, 2) if revenue > 0 else 0.0
    debt_to_equity = round(total_debt / equity, 2)
    current_ratio = round(current_assets / current_liabilities, 2)
    debt_to_ebitda = round(total_debt / ebitda, 2) if ebitda > 0 else 99.0

    flags: List[str] = []
    if current_ratio < 1.0:
        flags.append("Current ratio below 1.0 (short-term liquidity risk).")
    if debt_to_equity > 2.0:
        flags.append("High leverage (Debt-to-Equity > 2.0).")
    if debt_to_ebitda > 3.5:
        flags.append("Critical Debt-to-EBITDA ratio (> 3.5x).")
    if ebitda_margin < 10.0:
        flags.append("Compressed EBITDA margin (< 10%).")

    return {
        "ebitda_margin_pct": ebitda_margin,
        "debt_to_equity": debt_to_equity,
        "current_ratio": current_ratio,
        "debt_to_ebitda": debt_to_ebitda,
        "quantitative_flags": flags if flags else ["Indicators within healthy parameters."]
    }


def search_regulatory_policies(query: str) -> List[str]:
    """Simulate vector search (Qdrant) across Compliance, LGPD, and CVM regulations."""
    knowledge_base = [
        {
            "tags": ["data", "lgpd", "breach", "privacy", "customer", "customers", "technology"],
            "rule": (
                "Law 13,709/2018 (LGPD) Arts. 46 & 52: Companies processing personal data without "
                "encryption or incident logging face fines of up to 2% of revenue "
                "(capped at BRL 50 million per violation)."
            )
        },
        {
            "tags": ["debt", "credit", "balance", "audit", "cvm", "governance", "merger", "acquisition"],
            "rule": (
                "CVM Resolution 80/2022 & Brazilian Corporations Law: Undisclosed contingent liabilities "
                "in M&A transactions or debt issuances result in joint and several liability for executives."
            )
        },
        {
            "tags": ["environmental", "esg", "license", "permit", "ibama", "industry", "fine"],
            "rule": (
                "Law 9,605/1998 (Environmental Crimes Law): Operations without valid environmental permits "
                "lead to immediate suspension of activities and suspension of public credit lines."
            )
        },
        {
            "tags": ["corruption", "bidding", "procurement", "government", "public", "compliance", "anti-corruption", "anticorruption", "contract"],
            "rule": (
                "Law 12,846/2013 (Anti-Corruption Law): Lack of an effective integrity program "
                "aggravates administrative sanctions in contracts with the public sector."
            )
        }
    ]

    normalized_query = _normalize_text(query)
    matched = [
        item["rule"]
        for item in knowledge_base
        if any(_normalize_text(tag) in normalized_query for tag in item["tags"])
    ]

    if not matched:
        return [knowledge_base[0]["rule"], knowledge_base[1]["rule"]]
    return matched