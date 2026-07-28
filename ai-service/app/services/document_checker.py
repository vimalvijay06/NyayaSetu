"""
Document Checker Service
========================
Detects missing documents based on CaseCategory.
"""

from typing import List
from app.core.enums import CaseCategory
from app.schemas.case_state import CaseState

class DocumentCheckerService:
    def find_missing_documents(self, case_state: CaseState) -> List[str]:
        """Detect missing documents based on case category and existing documents."""
        existing_docs = {doc.document_type.value for doc in (case_state.documents or []) if doc.document_type}
        missing = []
        category = case_state.case_category

        if category == CaseCategory.RENTAL_DISPUTE:
            if "RENTAL_AGREEMENT" not in existing_docs:
                missing.append("Rental Agreement")
            if "INVOICE" not in existing_docs and "RECEIPT" not in existing_docs and "PAYMENT" not in existing_docs:
                missing.append("Payment Receipt")
            if "IMAGE" not in existing_docs:
                missing.append("Photos")

        elif category == CaseCategory.CONSUMER_DISPUTE:
            if "INVOICE" not in existing_docs:
                missing.append("Invoice")
            if "WARRANTY" not in existing_docs:
                missing.append("Warranty Card")
            if "IMAGE" not in existing_docs:
                missing.append("Product Photos")

        elif category == CaseCategory.SALARY_PF_GRIEVANCE:
            if "EMPLOYMENT_DOCUMENT" not in existing_docs:
                missing.append("Appointment Letter")
                missing.append("Salary Slip")
                missing.append("PF Details")

        elif category == CaseCategory.UNDERTRIAL_SUPPORT or case_state.workflow_type == "UNDERTRIAL":
            if "FIR" not in existing_docs and not case_state.fir_number:
                missing.append("FIR")
            if "CHARGE_SHEET" not in existing_docs:
                missing.append("Charge Sheet")
            if "COURT_ORDER" not in existing_docs:
                missing.append("Court Order")
            if not case_state.cnr:
                missing.append("Case Number (CNR)")

        return missing
