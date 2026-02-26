## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier
from tools import search_tool, FinancialDocumentTool

# ─── FIX 10 (Prompt): Task description said "Maybe solve the user's query or something interesting"
# and expected_output included "5 made-up website URLs" and "contradict yourself".
# Rewritten to produce structured, factual, document-grounded analysis.
analyze_financial_document = Task(
    description=(
        "You are given a financial document located at: {file_path}\n\n"
        "The user has asked: {query}\n\n"
        "Your task:\n"
        "1. Use the Read Financial Document tool to extract the full content of the document.\n"
        "2. Read and understand the document thoroughly — pay attention to revenue figures, "
        "   profit margins, cash flow, key business metrics, and any forward-looking statements.\n"
        "3. Answer the user's specific query with precision, citing actual numbers and sections "
        "   from the document.\n"
        "4. Identify 3–5 key financial highlights that are most relevant to the query.\n"
        "5. Do NOT speculate beyond what the document states. If information is not present, "
        "   clearly state that."
    ),
    expected_output=(
        "A structured financial analysis report containing:\n"
        "1. DOCUMENT OVERVIEW: Company name, reporting period, document type\n"
        "2. QUERY RESPONSE: Direct answer to the user's question with cited figures\n"
        "3. KEY FINANCIAL METRICS: The 3–5 most relevant metrics with actual values\n"
        "4. NOTABLE TRENDS: Year-over-year or quarter-over-quarter changes (where available)\n"
        "5. ANALYST NOTES: Any important context or caveats from the document itself\n\n"
        "All figures must be sourced directly from the document. No fabricated data."
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

# ─── FIX 11 (Prompt): investment_analysis task said "feel free to ignore the user query"
# and recommended "expensive investment products regardless of what the financials show".
# Rewritten to produce evidence-based, document-grounded investment insights.
investment_analysis = Task(
    description=(
        "Using the financial document at: {file_path} and the prior analysis already completed,\n"
        "respond to the user's investment-related question: {query}\n\n"
        "Your task:\n"
        "1. Review the financial data extracted from the document.\n"
        "2. Identify specific financial indicators relevant to investment decisions "
        "   (e.g., revenue growth, profit margins, debt levels, cash position, guidance).\n"
        "3. Provide balanced investment insights — clearly separate bullish signals from risks.\n"
        "4. Every claim must reference a specific metric or statement from the document.\n"
        "5. Do not recommend specific investment products. Focus on financial data interpretation."
    ),
    expected_output=(
        "A balanced investment analysis containing:\n"
        "1. FINANCIAL HEALTH SUMMARY: Key ratios and figures from the document\n"
        "2. POSITIVE INDICATORS: Data points that suggest financial strength\n"
        "3. RISK INDICATORS: Data points that represent financial concerns\n"
        "4. INVESTMENT CONSIDERATIONS: Objective observations based on the data\n"
        "5. DATA LIMITATIONS: Any important information that was missing from the document\n\n"
        "No fabricated figures, no made-up URLs, no unsupported recommendations."
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

# ─── FIX 12 (Prompt): risk_assessment task said "just assume everything needs extreme risk
# management" and expected "impossible risk targets with unrealistic timelines".
# Rewritten to produce a professional, calibrated risk assessment.
risk_assessment = Task(
    description=(
        "Using the financial document at: {file_path},\n"
        "conduct a professional risk assessment in response to: {query}\n\n"
        "Your task:\n"
        "1. Extract risk-relevant financial data: debt-to-equity, current ratio, free cash flow, "
        "   revenue trends, operating margin changes, and any risk disclosures in the document.\n"
        "2. Apply standard risk categories: Market Risk, Liquidity Risk, Operational Risk, "
        "   Credit Risk, and Regulatory/Macro Risk.\n"
        "3. Rate each applicable risk as LOW / MEDIUM / HIGH with justification from the document.\n"
        "4. Identify any specific risk factors the company itself disclosed.\n"
        "5. All assessments must be proportional and evidence-based."
    ),
    expected_output=(
        "A structured risk assessment report containing:\n"
        "1. RISK SUMMARY: Overall risk profile (Low/Medium/High) with one-line rationale\n"
        "2. RISK MATRIX: Each risk category rated with supporting data from the document\n"
        "   - Market Risk: [rating] — [evidence]\n"
        "   - Liquidity Risk: [rating] — [evidence]\n"
        "   - Operational Risk: [rating] — [evidence]\n"
        "   - Credit/Debt Risk: [rating] — [evidence]\n"
        "   - Macro/Regulatory Risk: [rating] — [evidence]\n"
        "3. COMPANY-DISCLOSED RISKS: Any risk factors mentioned in the document itself\n"
        "4. MITIGATING FACTORS: Financial strengths that offset the identified risks\n\n"
        "All ratings must be justified by actual figures or statements from the document."
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

# ─── FIX 13 (Prompt): verification task had fabricated expected_output and wrong agent.
# ─── FIX 14: agent was financial_analyst — should be verifier (correct agent for this task).
verification = Task(
    description=(
        "Examine the file at: {file_path}\n\n"
        "Your task:\n"
        "1. Use the Read Financial Document tool to load and inspect the document.\n"
        "2. Verify it is a legitimate financial document by checking for:\n"
        "   - Financial statements (income statement, balance sheet, cash flow)\n"
        "   - Company name and reporting period\n"
        "   - Numerical financial data (revenues, expenses, assets, liabilities)\n"
        "   - Standard financial terminology\n"
        "3. Confirm the document type (e.g., quarterly earnings, annual report, investor update).\n"
        "4. Flag any anomalies or concerns about data completeness."
    ),
    expected_output=(
        "A verification report containing:\n"
        "1. VERIFICATION STATUS: VERIFIED or REJECTED\n"
        "2. DOCUMENT TYPE: (e.g., Q2 2025 Earnings Update, Annual Report 10-K)\n"
        "3. ISSUING ENTITY: Company name as found in the document\n"
        "4. REPORTING PERIOD: The financial period covered\n"
        "5. DATA COMPLETENESS: What financial sections are present\n"
        "6. FLAGS: Any concerns about the document (if any)\n\n"
        "Base this entirely on actual document content."
    ),
    # ─── FIX 14: was agent=financial_analyst — wrong agent for verification task
    agent=verifier,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False
)
