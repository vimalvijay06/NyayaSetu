"""
NyayaSetu AI Service — Case Verification Service
=================================================
Deterministic verification engine comparing user-provided facts against official/provider records.
Gemini is NEVER used to perform verification matching; verification results are 100% authoritative.
"""

import re
from typing import Any, Dict, List
from app.schemas.case_state import CaseState
from app.schemas.verification_schemas import FieldVerification, CaseVerificationResult


class CaseVerificationService:
    """
    Deterministic comparative verification service.
    """

    @staticmethod
    def clean_val(val: Any) -> str:
        if val is None:
            return ""
        return re.sub(r"[^a-zA-Z0-9]", "", str(val)).lower().strip()

    def verify_case(self, case_state: CaseState, provider_record: Dict[str, Any]) -> CaseVerificationResult:
        """
        Compare user provided CaseState facts against retrieved provider record deterministically.
        """
        discrepancies: List[FieldVerification] = []
        missing_info: List[str] = []
        
        provider_name = str(provider_record.get("provider", provider_record.get("source", "MOCK"))).upper()

        # Fields to compare
        compare_fields = {
            "fir_number": case_state.fir_number,
            "court": case_state.court,
            "district": case_state.district,
        }

        for field, user_val in compare_fields.items():
            provider_val = provider_record.get(field)

            if user_val is None:
                status = "NOT_PROVIDED"
                missing_info.append(field)
            elif provider_val is None:
                status = "NOT_AVAILABLE"
            elif self.clean_val(user_val) == self.clean_val(provider_val):
                status = "MATCH"
            else:
                status = "MISMATCH"

            discrepancies.append(FieldVerification(
                field=field,
                provided_value=user_val,
                provider_value=provider_val,
                status=status,
                source=provider_name
            ))

        # Acts comparison
        user_acts = case_state.acts_sections or []
        provider_acts = provider_record.get("acts_sections")

        if not user_acts:
            acts_status = "NOT_PROVIDED"
            missing_info.append("acts_sections")
        elif provider_acts is None:
            acts_status = "NOT_AVAILABLE"
        else:
            user_clean = {self.clean_val(x) for x in user_acts}
            provider_clean = {self.clean_val(x) for x in provider_acts}
            if user_clean == provider_clean:
                acts_status = "MATCH"
            else:
                acts_status = "MISMATCH"

        discrepancies.append(FieldVerification(
            field="acts_sections",
            provided_value=user_acts,
            provider_value=provider_acts,
            status=acts_status,
            source=provider_name
        ))

        return CaseVerificationResult(
            provider=provider_name,
            case_found=True,
            verified_facts=provider_record,
            discrepancies=discrepancies,
            missing_information=missing_info
        )
