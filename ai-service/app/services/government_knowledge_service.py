import os
import json
from typing import List, Dict, Any, Optional
from app.services.government_rule_loader import GovernmentRuleLoader

class GovernmentKnowledgeService:
    """
    Exposes query interfaces for the local Government Legal Knowledge Archive.
    Manages active rule versions, exceptions, and checks raw file integrity.
    """

    def __init__(self, base_dir: Optional[str] = None):
        if base_dir:
            self.base_dir = base_dir
        else:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            self.base_dir = os.path.abspath(
                os.path.join(current_dir, "..", "knowledge", "government")
            )
        
        self.loader = GovernmentRuleLoader(self.base_dir)
        self.rules: List[Dict[str, Any]] = []
        self._healthy = False
        self._validation_status = "OK"
        self._initialize_service()

    def _initialize_service(self):
        try:
            # 1. Load active BNSS Section 479 rules
            self.rules = self.loader.load_and_validate_rules("normalized/bnss/bnss_479_rules.json")
            
            # 2. Check raw source integrity
            raw_path = os.path.join(self.base_dir, "raw", "bnss", "raw_bnss_479.txt")
            if not os.path.exists(raw_path):
                self._validation_status = "LEGAL_KNOWLEDGE_VALIDATION_FAILED"
                self._healthy = False
                return

            # Validate metadata file
            meta_path = os.path.join(self.base_dir, "metadata", "bnss", "bnss_479_metadata.json")
            if not os.path.exists(meta_path):
                self._validation_status = "LEGAL_KNOWLEDGE_VALIDATION_FAILED"
                self._healthy = False
                return

            self._healthy = True
            self._validation_status = "OK"
        except Exception:
            self._healthy = False
            self._validation_status = "LEGAL_KNOWLEDGE_VALIDATION_FAILED"

    def is_healthy(self) -> bool:
        return self._healthy

    def get_validation_status(self) -> str:
        return self._validation_status

    def get_active_rules(self) -> List[Dict[str, Any]]:
        if not self._healthy:
            return []
        return [r for r in self.rules if r.get("effective", True)]

    def get_rules_for_act(self, act: str) -> List[Dict[str, Any]]:
        active = self.get_active_rules()
        return [r for r in active if r.get("act", "").strip().upper() == act.strip().upper()]

    def get_rules_for_section(self, act: str, section: str) -> List[Dict[str, Any]]:
        rules = self.get_rules_for_act(act)
        return [r for r in rules if r.get("section", "").strip() == section.strip()]

    def get_rule(self, rule_id: str) -> Optional[Dict[str, Any]]:
        for r in self.rules:
            if r.get("rule_id") == rule_id:
                return r
        return None

    def get_source_metadata(self, rule_id: str) -> Optional[Dict[str, Any]]:
        rule = self.get_rule(rule_id)
        if not rule:
            return None
        
        meta_path = os.path.join(self.base_dir, "metadata", "bnss", "bnss_479_metadata.json")
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        
        return {
            "authority": rule.get("source_authority"),
            "act": rule.get("act"),
            "section": rule.get("section"),
            "source_status": rule.get("source_status"),
            "version": rule.get("version"),
            "verified_at": rule.get("verified_at"),
            "source_url": rule.get("source_url")
        }

    def get_active_version(self, rule_id: str) -> Optional[str]:
        rule = self.get_rule(rule_id)
        if rule:
            return rule.get("version")
        return None
