import os
import json
from datetime import date
from typing import List, Dict, Any, Tuple, Optional
from app.schemas.case_state import CaseState, RiskFinding
from app.core.enums import LegalReviewStatus, RiskSeverity
from app.services.government_knowledge_service import GovernmentKnowledgeService
from app.services.offence_knowledge_service import OffenceKnowledgeService
from app.services.detention_calculation_service import DetentionCalculationService

class EligibilityService:
    """
    Statutory rule engine for Citizen risk screening and Undertrial eligibility screening.
    Loads BNSS Section 479 rules dynamically via GovernmentKnowledgeService and OffenceKnowledgeService.
    Runs 100% offline.
    """

    def __init__(self):
        self.gov_service = GovernmentKnowledgeService()
        self.offence_service = OffenceKnowledgeService()
        self._load_citizen_rules()

    def _load_citizen_rules(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        citizen_rules_path = os.path.abspath(
            os.path.join(current_dir, "..", "knowledge", "risk_rules", "citizen_risk_rules.json")
        )
        if os.path.exists(citizen_rules_path):
            try:
                with open(citizen_rules_path, "r", encoding="utf-8") as f:
                    self.citizen_rules = json.load(f)
            except Exception:
                self.citizen_rules = []
        else:
            self.citizen_rules = []

    def evaluate_citizen_risks(self, case_state: CaseState) -> Tuple[List[RiskFinding], List[str], int, str]:
        """
        Evaluate citizen problem description against rules.
        """
        findings: List[RiskFinding] = []
        missing_info: List[str] = []
        priority_score = 0
        reasons: List[str] = []

        category_str = str(case_state.case_category)
        if hasattr(case_state.case_category, "value"):
            category_str = case_state.case_category.value

        if category_str == "RENTAL_DISPUTE":
            facts = case_state.extracted_facts or {}
            if not facts.get("amount"):
                missing_info.append("amount")

            if missing_info:
                explanation = "Insufficient information to proceed with full contract risk analysis."
                return findings, missing_info, 0, explanation

        problem_text = (case_state.problem_description or "").lower()
        if case_state.documents:
            for doc in case_state.documents:
                if doc.ocr_text:
                    problem_text += " " + doc.ocr_text.lower()

        for rule in self.citizen_rules:
            if rule.get("case_category") != category_str:
                continue

            rule_id = rule.get("rule_id")
            triggered = False

            if rule_id == "CIT_RENT_01":
                if "deposit" in problem_text and not any(x in problem_text for x in ["day", "month", "week", "timeline", "return date"]):
                    triggered = True
            elif rule_id == "CIT_RENT_02":
                if any(x in problem_text for x in ["non-refundable", "non refundable", "never be refunded", "no refund"]):
                    triggered = True
            elif rule_id == "CIT_SALARY_01":
                if any(x in problem_text for x in ["salary", "wage", "pay"]):
                    triggered = True

            if triggered:
                severity = rule.get("severity", "MEDIUM")
                score_map = {"LOW": 10, "MEDIUM": 30, "HIGH": 60, "CRITICAL": 90}
                priority_score = max(priority_score, score_map.get(severity, 30))

                findings.append(RiskFinding(
                    risk_type=rule.get("risk_type"),
                    severity=severity,
                    description=rule.get("explanation"),
                    evidence=case_state.problem_description,
                    source="PROTOTYPE_SCREENING_RULE",
                    confidence_basis="Deterministic rule-based trigger match on keywords",
                    human_review_required=severity in ["HIGH", "CRITICAL"]
                ))
                reasons.append(f"Triggered rule {rule_id}: {rule.get('risk_type')}")

        if findings:
            explanation = "Document legal health check completed. Identified potential risk flags: " + ", ".join(reasons)
        else:
            explanation = "Screening completed. No immediate risk flags detected from available rules."
            priority_score = 10

        return findings, missing_info, priority_score, explanation

    def evaluate_undertrial_eligibility(
        self, case_state: CaseState
    ) -> Tuple[str, List[str], List[str], int, Dict[str, Any]]:
        """
        Evaluate case facts against official BNSS Section 479 rules loaded from archive.
        """
        # 1. Discrepancy Gate
        if case_state.discrepancies and len(case_state.discrepancies) > 0:
            return (
                "HUMAN_REVIEW_REQUIRED",
                ["Critical case information contains a verification discrepancy: " + ", ".join(case_state.discrepancies)],
                [],
                100,
                {"discrepancies": case_state.discrepancies}
            )

        # 2. Extract input variables
        verified = case_state.verified_facts or {}
        custody_info = verified.get("custody_information") or {}
        if not custody_info and case_state.extracted_facts:
            custody_info = case_state.extracted_facts.get("custody_info") or {}

        # Custody dates & duration check
        custody_start = custody_info.get("detention_start_date") or verified.get("detention_start_date")
        duration_days = custody_info.get("custody_duration_days") or verified.get("custody_duration_days")
        
        evaluation_date_str = date.today().isoformat()

        # Exclusions delay
        excluded_delay = verified.get("excluded_delay", 0)

        # Offence information
        acts = case_state.acts_sections or verified.get("acts_sections")

        # Offender status
        is_first_offender = verified.get("is_first_time_offender")
        if is_first_offender is None and case_state.extracted_facts:
            is_first_offender = case_state.extracted_facts.get("is_first_time_offender")

        has_multiple_cases = verified.get("has_multiple_pending_cases", False)

        # Calculate custody duration using DetentionCalculationService if start date is provided
        calc_details = {}
        if custody_start:
            try:
                calc_details = DetentionCalculationService.calculate_detention(
                    custody_start_date=custody_start,
                    evaluation_date=evaluation_date_str,
                    excluded_days=excluded_delay
                )
                duration_days = calc_details["effective_detention_days"]
            except Exception:
                pass

        # 3. Offence details lookup from OffenceKnowledgeService
        max_imprisonment = verified.get("max_imprisonment_days")
        if max_imprisonment is None and case_state.extracted_facts:
            max_imprisonment = case_state.extracted_facts.get("max_imprisonment_days")

        has_death = verified.get("has_death_penalty", False)
        has_life = verified.get("has_life_imprisonment", False)

        # Query OffenceKnowledgeService for acts/sections
        resolved_from_offence_service = False
        if acts:
            max_impr_resolved = 0
            for act in acts:
                offence_details = self.offence_service.get_offence_details(act)
                if offence_details:
                    resolved_from_offence_service = True
                    max_impr_resolved = max(max_impr_resolved, offence_details.get("max_imprisonment_days", 0))
                    if offence_details.get("has_death_penalty"):
                        has_death = True
                    if offence_details.get("has_life_imprisonment"):
                        has_life = True
            
            if resolved_from_offence_service and max_impr_resolved > 0:
                max_imprisonment = max_impr_resolved

        # 4. Check for missing information
        missing_fields = []
        if duration_days is None:
            missing_fields.append("custody_duration_days")
        if not acts:
            missing_fields.append("acts_sections")
        if max_imprisonment is None:
            missing_fields.append("max_imprisonment_days")

        if missing_fields:
            return (
                "INSUFFICIENT_INFORMATION",
                ["Required statutory parameters are missing for rule evaluation."],
                missing_fields,
                0,
                {}
            )

        try:
            effective_duration = int(duration_days)
            max_sentence = int(max_imprisonment)
        except Exception:
            return (
                "INSUFFICIENT_INFORMATION",
                ["Required statutory parameters are not valid integers."],
                missing_fields,
                0,
                {}
            )

        # 5. Load rules dynamically via GovernmentKnowledgeService
        active_rules = self.gov_service.get_rules_for_act("Bharatiya Nagarik Suraksha Sanhita, 2023")
        if not active_rules:
            # Fallback to general rules list if act description has minor format differences
            active_rules = self.gov_service.get_active_rules()

        if not active_rules:
            return (
                "INSUFFICIENT_INFORMATION",
                ["No active statutory rules loaded in the government knowledge service."],
                [],
                0,
                {}
            )

        reasons = []
        status = "NOT_CURRENTLY_FLAGGED"
        priority_score = 30
        triggered_rules = []

        # Check exclusions
        if has_death or has_life:
            reasons.append("Detention does not qualify under BNSS Section 479 because the offence carries a potential death penalty or life imprisonment.")
            return status, reasons, [], priority_score, {
                "custody_duration_days": effective_duration,
                "max_imprisonment_days": max_sentence,
                "exclusions_triggered": True,
                "calculation_details": calc_details
            }

        if has_multiple_cases:
            reasons.append("Detention does not qualify under BNSS Section 479 due to multiple pending cases or offences against the undertrial.")
            return status, reasons, [], priority_score, {
                "custody_duration_days": effective_duration,
                "max_imprisonment_days": max_sentence,
                "exclusions_triggered": True,
                "calculation_details": calc_details
            }

        # Evaluate loaded rule logic
        for rule in active_rules:
            rule_id = rule.get("rule_id")
            
            # First-time offender rule
            if rule_id == "BNSS_479_01" and is_first_offender is True:
                threshold = max_sentence / 3.0
                if effective_duration >= threshold:
                    status = rule.get("screening_result", "POTENTIALLY_ELIGIBLE_FOR_REVIEW")
                    reasons.append(
                        f"First-time offender has undergone {effective_duration} days of detention, exceeding the one-third threshold ({int(threshold)} days) of maximum sentence under BNSS Sec 479(1) Proviso 1."
                    )
                    triggered_rules.append(rule_id)
                    priority_score = 90
                    break
                else:
                    reasons.append(
                        f"First-time offender detention duration of {effective_duration} days does not meet the one-third threshold of {int(threshold)} days."
                    )

            # General offender rule
            elif rule_id == "BNSS_479_02":
                threshold = max_sentence / 2.0
                if effective_duration >= threshold:
                    status = rule.get("screening_result", "POTENTIALLY_ELIGIBLE_FOR_REVIEW")
                    reasons.append(
                        f"Undertrial has undergone {effective_duration} days of detention, exceeding the one-half threshold ({int(threshold)} days) of maximum sentence under BNSS Sec 479(1)."
                    )
                    triggered_rules.append(rule_id)
                    priority_score = 95
                    break
                else:
                    if is_first_offender is None or str(is_first_offender).upper() == "UNKNOWN":
                        one_third_threshold = max_sentence / 3.0
                        if effective_duration >= one_third_threshold:
                            status = "HUMAN_REVIEW_REQUIRED"
                            reasons.append(
                                f"Offender status is UNKNOWN. Detention of {effective_duration} days meets the first-time offender one-third threshold ({int(one_third_threshold)} days) but not the general one-half threshold ({int(threshold)} days). Requires verification."
                            )
                            priority_score = 70
                            triggered_rules.append(rule_id)
                            break
                        else:
                            reasons.append(
                                f"Detention duration of {effective_duration} days does not meet the threshold of {int(one_third_threshold)} days."
                            )
                    else:
                        reasons.append(
                            f"Undertrial detention duration of {effective_duration} days does not meet the one-half threshold of {int(threshold)} days."
                        )

        data_payload = {
            "custody_duration_days": effective_duration,
            "max_imprisonment_days": max_sentence,
            "is_first_time_offender": is_first_offender,
            "has_multiple_pending_cases": has_multiple_cases,
            "rules_evaluated": triggered_rules or ["BNSS_479_01", "BNSS_479_02"],
            "source_status": "OFFICIAL_VERIFIED",
            "calculation_details": calc_details
        }

        return status, reasons, [], priority_score, data_payload
