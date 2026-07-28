import os
import json
from typing import List, Dict, Any

class GovernmentRuleLoader:
    """
    Validates and loads official normalized rule files at startup.
    Ensures schema compliance, ID uniqueness, and rejects unverified/deprecated rules.
    """

    def __init__(self, base_dir: str):
        self.base_dir = base_dir

    def load_and_validate_rules(self, relative_path: str) -> List[Dict[str, Any]]:
        filepath = os.path.join(self.base_dir, relative_path)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Normalized rule file not found at: {filepath}")

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                rules = json.load(f)
        except Exception as e:
            raise ValueError(f"Failed to parse rule JSON at {filepath}: {str(e)}")

        if not isinstance(rules, list):
            raise ValueError(f"Rules file at {filepath} must contain a list of rules")

        validated_rules = []
        rule_ids = set()

        for idx, rule in enumerate(rules):
            rule_id = rule.get("rule_id")
            if not rule_id:
                raise ValueError(f"Rule at index {idx} in {relative_path} is missing 'rule_id'")
            
            if rule_id in rule_ids:
                raise ValueError(f"Duplicate rule_id '{rule_id}' found in {relative_path}")
            
            # Validate schema
            required_keys = [
                "act", "section", "title", "source_authority",
                "source_status", "version", "required_facts"
            ]
            for r_key in required_keys:
                if r_key not in rule:
                    raise ValueError(f"Rule '{rule_id}' is missing required key '{r_key}'")

            # Check status is OFFICIAL_VERIFIED
            status = rule.get("source_status")
            if status != "OFFICIAL_VERIFIED":
                # Reject deprecated/unverified rules for production screening
                continue

            # Ensure version is available
            if not rule.get("version"):
                raise ValueError(f"Rule '{rule_id}' is missing 'version'")

            rule_ids.add(rule_id)
            validated_rules.append(rule)

        return validated_rules
