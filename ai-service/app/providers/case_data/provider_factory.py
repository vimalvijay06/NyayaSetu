"""
NyayaSetu AI Service — Case Data Provider Factory
===================================================
Factory for selecting the active CaseDataProvider.
Hierarchy:
1. Legitimately configured Authorized Official Provider
2. Configured Official SMS Pull Provider
3. Official User-Assisted eCourts Provider
4. MockCaseDataProvider (ONLY when explicitly in "mock" mode)
"""

from typing import Optional
from app.core.config import settings
from app.providers.case_data.base_provider import BaseCaseDataProvider
from app.providers.case_data.mock_provider import MockCaseDataProvider
from app.providers.case_data.user_assisted_provider import ECourtsUserAssistedProvider
from app.providers.case_data.sms_pull_provider import ECourtsSmsPullProvider
from app.providers.case_data.authorized_provider import AuthorizedECourtsProvider


class CaseDataProviderFactory:
    """Factory selecting the appropriate CaseDataProvider."""

    @staticmethod
    def get_provider(provider_type_override: Optional[str] = None) -> BaseCaseDataProvider:
        mode = provider_type_override or getattr(settings, "CASE_DATA_PROVIDER", "mock")
        mode = mode.lower().strip()

        # 1. Check if authorized API is explicitly requested or configured
        authorized = AuthorizedECourtsProvider()
        if mode == "authorized" or (mode != "mock" and authorized.is_configured()):
            return authorized

        # 2. Check SMS pull provider
        if mode == "sms":
            return ECourtsSmsPullProvider()

        # 3. Check user-assisted provider
        if mode == "user_assisted" or mode == "ecourts":
            return ECourtsUserAssistedProvider()

        # 4. Fallback to mock provider only when configured for mock/test development
        return MockCaseDataProvider()
