import os
import json
from typing import Dict, Any, Optional

class OffenceKnowledgeService:
    """
    Retrieves verified statutory offence metadata (e.g. maximum imprisonment duration,
    death penalty, and life imprisonment exceptions) from a local legal archive.
    """

    def __init__(self, archive_path: Optional[str] = None):
        if archive_path:
            self.archive_path = archive_path
        else:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            self.archive_path = os.path.abspath(
                os.path.join(
                    current_dir,
                    "..",
                    "knowledge",
                    "government",
                    "metadata",
                    "offence_imprisonment_mapping.json"
                )
            )
        self.offences: Dict[str, Any] = {}
        self._load_archive()

    def _load_archive(self):
        if os.path.exists(self.archive_path):
            try:
                with open(self.archive_path, "r", encoding="utf-8") as f:
                    self.offences = json.load(f)
            except Exception:
                self.offences = {}

    def get_offence_details(self, act_section: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves parameters for a given offence act/section (e.g. 'IPC Section 379').
        Does NOT guess if unknown.
        """
        if not act_section:
            return None
        
        # Clean query string to match mapping keys
        query = act_section.strip()
        
        # Exact match
        if query in self.offences:
            return self.offences[query]
            
        # Case insensitive/partial key resolution
        query_upper = query.upper()
        for key, val in self.offences.items():
            if key.upper() == query_upper:
                return val
                
        return None
