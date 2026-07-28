"""
NyayaSetu AI Service — eCourts User-Assisted Case Data Provider
===============================================================
Handles official eCourts web flow where public access requires CAPTCHA human action.
Never attempts to bypass CAPTCHA or scrape private endpoints.
"""

from typing import Any, Dict, Optional
from datetime import datetime
from app.providers.case_data.base_provider import BaseCaseDataProvider
from app.schemas.case_data_schemas import CaseDataRecord
from app.core.enums import CaseDataProvenance


class ECourtsUserAssistedProvider(BaseCaseDataProvider):
    """
    Provider handling official public web flow requiring human CAPTCHA verification.
    """

    def __init__(self):
        self.imported_records: Dict[str, CaseDataRecord] = {}

    def register_imported_result(self, record: CaseDataRecord) -> None:
        """Register an imported official eCourts result completed by the user."""
        self.imported_records[record.cnr.strip().upper()] = record

    async def get_case_by_cnr(self, cnr: str) -> Optional[Dict[str, Any]]:
        cnr_clean = cnr.strip().upper()
        
        # Check if user has already supplied an imported official result for this CNR
        if cnr_clean in self.imported_records:
            return self.imported_records[cnr_clean].model_dump()
            
        # Emit special payload indicating CAPTCHA action required
        return {
            "cnr": cnr_clean,
            "requires_human_action": True,
            "reason": "ECOURTS_CAPTCHA_REQUIRED",
            "message": "Official eCourts portal requires manual CAPTCHA verification to retrieve current record.",
            "source_status": CaseDataProvenance.OFFICIAL_USER_ASSISTED,
            "is_mock": False
        }

    async def get_fir_details(self, fir_number: str, district: str) -> Optional[Dict[str, Any]]:
        return None

    async def get_custody_info(self, cnr: str) -> Optional[Dict[str, Any]]:
        return None
