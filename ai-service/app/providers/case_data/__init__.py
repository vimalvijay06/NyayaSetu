"""NyayaSetu AI Service — Case Data Provider Package."""
from app.providers.case_data.base_provider import BaseCaseDataProvider
from app.providers.case_data.mock_provider import MockCaseDataProvider

__all__ = ["BaseCaseDataProvider", "MockCaseDataProvider"]
