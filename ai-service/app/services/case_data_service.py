"""
NyayaSetu AI Service — Case Data Service
==========================================
Service interface wrapping CaseDataProvider selection via CaseDataProviderFactory.
"""

from typing import Any, Dict, Optional
from app.core.config import settings
from app.providers.case_data.base_provider import BaseCaseDataProvider
from app.providers.case_data.provider_factory import CaseDataProviderFactory


class CaseDataServiceError(Exception):
    """Base exception for Case Data Service errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class CaseDataService:
    """Case data management service utilizing provider auto-selection factory."""

    def __init__(self, provider_override: Optional[BaseCaseDataProvider] = None):
        self.provider = provider_override or CaseDataProviderFactory.get_provider()

    def get_provider(self) -> BaseCaseDataProvider:
        return self.provider

    async def get_case_by_cnr(self, cnr: str) -> Optional[Dict[str, Any]]:
        try:
            return await self.provider.get_case_by_cnr(cnr)
        except Exception as e:
            raise CaseDataServiceError("CASE_DATA_PROVIDER_ERROR", f"Error fetching case by CNR: {str(e)}")

    async def get_fir_details(self, fir_number: str, district: str) -> Optional[Dict[str, Any]]:
        try:
            return await self.provider.get_fir_details(fir_number, district)
        except Exception as e:
            raise CaseDataServiceError("CASE_DATA_PROVIDER_ERROR", f"Error fetching FIR details: {str(e)}")

    async def get_custody_info(self, cnr: str) -> Optional[Dict[str, Any]]:
        try:
            return await self.provider.get_custody_info(cnr)
        except Exception as e:
            raise CaseDataServiceError("CASE_DATA_PROVIDER_ERROR", f"Error fetching custody info: {str(e)}")
