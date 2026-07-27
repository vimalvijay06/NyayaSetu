"""NyayaSetu AI Service — Legal Sources Provider Package."""
from abc import ABC, abstractmethod
from typing import List, Optional
from app.schemas.case_state import LegalSource


class BaseLegalSourcesProvider(ABC):
    """Abstract interface for legal source retrieval (Laws, Judgments, Legal-Aid rules)."""

    @abstractmethod
    async def search_legal_provisions(self, query: str, category: Optional[str] = None) -> List[LegalSource]:
        """Search verified laws and legal provisions."""
        pass

    @abstractmethod
    async def search_precedents(self, query: str, court: Optional[str] = None) -> List[LegalSource]:
        """Search verified legal precedents/judgments."""
        pass
