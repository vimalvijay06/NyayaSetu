"""
NyayaSetu AI Service — Mock Case Data Provider
==============================================
Mock implementation of BaseCaseDataProvider for hackathon development and testing.

Allows the team to build and test undertrial workflows without scraping or
accessing real court systems.
"""

from typing import Any, Dict, Optional
from app.providers.case_data.base_provider import BaseCaseDataProvider


class MockCaseDataProvider(BaseCaseDataProvider):
    """
    Mock Case Data Provider loaded during local development.
    """

    def __init__(self):
        self._demo_cases = {
            "MHAH010012342023": {
                "cnr": "MHAH010012342023",
                "fir_number": "FIR-102/2023",
                "court": "District & Sessions Court, Pune",
                "district": "Pune",
                "state": "Maharashtra",
                "case_type": "Bail Application",
                "case_status": "PENDING_HEARING",
                "acts_sections": ["IPC Section 379", "IPC Section 411"],
                "next_hearing_date": "2026-08-15",
                "judge": "Hon'ble District Judge-3",
                "is_first_time_offender": True,
                "has_multiple_pending_cases": False,
                "has_death_penalty": False,
                "has_life_imprisonment": False,
                "max_imprisonment_days": 1095,
                "custody_information": {
                    "in_custody": True,
                    "detention_start_date": "2025-06-10",
                    "facility": "Yerwada Central Jail",
                    "custody_duration_days": 412
                }
            }
        }

    async def get_case_by_cnr(self, cnr: str) -> Optional[Dict[str, Any]]:
        """Return mock case data for registered demo CNR or structured synthetic response."""
        cnr_clean = cnr.strip().upper()
        if "NOTFOUND" in cnr_clean or cnr_clean.endswith("99"):
            return None
            
        if cnr_clean in self._demo_cases:
            return self._demo_cases[cnr_clean]
        
        # Return generic mock response for testing any valid format CNR
        return {
            "cnr": cnr_clean,
            "fir_number": "FIR-DEMO/2024",
            "court": "Demo Magistrate Court",
            "district": "Demo District",
            "state": "Demo State",
            "case_type": "Undertrial Review",
            "case_status": "UNDER_INVESTIGATION",
            "acts_sections": ["IPC Section 354"],
            "next_hearing_date": "2026-09-01",
            "custody_information": {
                "in_custody": True,
                "detention_start_date": "2026-01-15",
                "facility": "Central Prison",
                "custody_duration_days": 193
            }
        }

    async def get_fir_details(self, fir_number: str, district: str) -> Optional[Dict[str, Any]]:
        return {
            "fir_number": fir_number,
            "district": district,
            "police_station": "City Central PS",
            "registration_date": "2025-05-20",
            "acts_sections": ["IPC Section 379"],
            "status": "CHARGESHEET_FILED"
        }

    async def get_custody_info(self, cnr: str) -> Optional[Dict[str, Any]]:
        case_info = await self.get_case_by_cnr(cnr)
        if case_info and "custody_information" in case_info:
            return case_info["custody_information"]
        return None
