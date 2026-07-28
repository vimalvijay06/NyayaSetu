import os
import json
import hashlib
from typing import Dict, Any, List, Optional

class GovernmentKnowledgeUpdater:
    """
    Manages loading, hashing, version verification, and updates for the
    local Government Legal Knowledge Archive.
    """

    def __init__(self, base_dir: Optional[str] = None):
        if base_dir:
            self.base_dir = base_dir
        else:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            self.base_dir = os.path.abspath(os.path.join(current_dir, "..", "knowledge", "government"))
        
        self.metadata_path = os.path.join(self.base_dir, "metadata", "sources_metadata.json")
        self.sources = []
        self._load_metadata()

    def _load_metadata(self):
        if os.path.exists(self.metadata_path):
            try:
                with open(self.metadata_path, "r", encoding="utf-8") as f:
                    self.sources = json.load(f)
            except Exception:
                self.sources = []

    def get_source_by_id(self, source_id: str) -> Optional[Dict[str, Any]]:
        for src in self.sources:
            if src.get("source_id") == source_id:
                return src
        return None

    def calculate_file_hash(self, relative_path: str) -> str:
        filepath = os.path.join(self.base_dir, relative_path)
        if not os.path.exists(filepath):
            return ""
        try:
            hasher = hashlib.sha256()
            with open(filepath, "rb") as f:
                buf = f.read()
                hasher.update(buf)
            return hasher.hexdigest()
        except Exception:
            return ""

    def load_normalized_rules(self, source_id: str) -> List[Dict[str, Any]]:
        src = self.get_source_by_id(source_id)
        if not src:
            return []
        
        rel_file = src.get("local_file")
        if not rel_file:
            return []
        
        filepath = os.path.join(self.base_dir, rel_file)
        if not os.path.exists(filepath):
            return []
        
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
