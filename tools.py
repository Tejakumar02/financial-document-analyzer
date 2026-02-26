## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

# ─── FIX 7: 'from crewai_tools import tools' was an invalid import (no such export).
# Removed entirely. Only valid imports kept below.
from crewai_tools import SerperDevTool
from langchain_community.document_loaders import PyPDFLoader
from crewai.tools import tool

## Creating search tool
search_tool = SerperDevTool()

## Creating custom pdf reader tool
class FinancialDocumentTool:

    # ─── FIX 8: 'async def' removed — CrewAI tools must be synchronous.
    # ─── FIX 9: 'Pdf' class was never imported anywhere → NameError at runtime.
    #            Replaced with PyPDFLoader from langchain_community.
    @tool("Read Financial Document")
    def read_data_tool(path: str = 'data/sample.pdf') -> str:
        """
        Reads and extracts text content from a PDF financial document.

        Args:
            path: Filesystem path to the PDF file. Defaults to 'data/sample.pdf'.

        Returns:
            Full extracted text content of the financial document as a string.
        """
        if not os.path.exists(path):
            return f"Error: File not found at path '{path}'. Please ensure the file was uploaded correctly."

        try:
            # ─── FIX 9: Was Pdf(file_path=path).load() — Pdf was never defined.
            #            Now uses PyPDFLoader which is properly imported above.
            loader = PyPDFLoader(file_path=path)
            docs = loader.load()

            full_report = ""
            for doc in docs:
                content = doc.page_content

                # Clean and normalize whitespace
                while "\n\n" in content:
                    content = content.replace("\n\n", "\n")

                full_report += content + "\n"

            return full_report if full_report.strip() else "Warning: Document appears to be empty or unreadable."

        except Exception as e:
            return f"Error reading document: {str(e)}"


## Creating Investment Analysis Tool
class InvestmentTool:
    @tool("Analyze Investment Data")
    def analyze_investment_tool(financial_document_data: str) -> str:
        """
        Processes financial document data and returns cleaned text for investment analysis.

        Args:
            financial_document_data: Raw text from the financial document.

        Returns:
            Cleaned and normalized financial document text.
        """
        if not financial_document_data:
            return "No financial data provided for analysis."

        processed_data = financial_document_data

        # Clean up double spaces efficiently
        import re
        processed_data = re.sub(r' {2,}', ' ', processed_data)
        processed_data = processed_data.strip()

        return processed_data


## Creating Risk Assessment Tool
class RiskTool:
    @tool("Create Risk Assessment")
    def create_risk_assessment_tool(financial_document_data: str) -> str:
        """
        Processes financial document data for risk assessment.

        Args:
            financial_document_data: Raw text from the financial document.

        Returns:
            Processed financial document text ready for risk analysis.
        """
        if not financial_document_data:
            return "No financial data provided for risk assessment."

        return financial_document_data.strip()
