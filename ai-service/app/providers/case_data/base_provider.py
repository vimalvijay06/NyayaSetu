"""
NyayaSetu AI Service — Case Data Provider Abstract Base Class
===============================================================
Abstract interface for retrieving verified case data.

IMPORTANT GOVERNMENT-INTEGRATION RULE:
- Do NOT scrape government websites.
- Do NOT bypass CAPTCHA.
- Do NOT invent an eCourts API.

All case data integrations must implement this provider abstraction.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseCaseDataProvider(ABC):
    """
    Abstract Base Class for Case Data Providers (eCourts equivalent).
    """

    @abstractmethod
    async def get_case_by_cnr(self, cnr: str) -> Optional[Dict[str, Any]]:
        """
        Fetch verified case information by CNR (Case Number Record).

        Args:
            cnr: 16-character alphanumeric CNR number.

        Returns:
            Dict containing verified case facts or None if not found.
        """
        pass

    @abstractmethod
    async def get_fir_details(self, fir_number: str, district: str) -> Optional[Dict[str, Any]]:
        """
        Fetch verified FIR information.

        Args:
            fir_number: FIR identifier string.
            district: District name.

        Returns:
            Dict containing verified FIR facts or None if not found.
        """
        pass

    @abstractmethod
    async def get_custody_info(self, cnr: str) -> Optional[Dict[str, Any]]:
        """
        Fetch custody/detention details for an undertrial case.

        Args:
            cnr: Case CNR number.

        Returns:
            Dict containing custody details or None if unavailable.
        """
        pass
