import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.enums import WorkflowType, CaseCategory

client = TestClient(app)


def test_agent3_health():
    """Verify health endpoint output structure."""
    response = client.get("/api/agent3/health")
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "Agent 3"
    assert data["status"] == "healthy"
    assert data["gemini_required"] is False


def test_agent3_rules_list():
    """Verify loaded rules endpoint returns list of verified BNSS rules."""
    response = client.get("/api/agent3/knowledge/rules")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 2
    rule = data[0]
    assert "rule_id" in rule
    assert rule["source_status"] == "OFFICIAL_VERIFIED"


def test_agent3_rule_details():
    """Verify rule details endpoint."""
    response = client.get("/api/agent3/knowledge/rules/BNSS_479_01")
    assert response.status_code == 200
    data = response.json()
    assert data["rule_id"] == "BNSS_479_01"
    assert "source_provenance" in data
    assert data["source_provenance"]["authority"] == "India Code"


def test_agent3_rule_details_not_found():
    """Verify 404 behavior for unknown rule id."""
    response = client.get("/api/agent3/knowledge/rules/UNKNOWN_RULE_ID")
    assert response.status_code == 404


def test_api_screen_citizen():
    """Verify Citizen screening via POST endpoint."""
    payload = {
        "case_state": {
            "workflow_type": "CITIZEN",
            "case_category": "RENTAL_DISPUTE",
            "problem_description": "My landlord did not return my security deposit of 20000 rupees.",
            "extracted_facts": {"amount": 20000.0}
        }
    }
    response = client.post("/api/agent3/screen", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["agent_result"]["status"] == "SUCCESS"
    assert len(data["updated_case_state"]["risk_findings"]) >= 1


def test_api_screen_undertrial_eligible():
    """Verify Undertrial screening eligible check."""
    payload = {
        "case_state": {
            "workflow_type": "UNDERTRIAL",
            "acts_sections": ["IPC Section 379"],
            "verified_facts": {
                "is_first_time_offender": True,
                "max_imprisonment_days": 1095,
                "custody_information": {
                    "custody_duration_days": 400
                }
            }
        }
    }
    response = client.post("/api/agent3/screen", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["agent_result"]["status"] == "SUCCESS"
    screening = data["updated_case_state"]["eligibility_screening"]
    assert screening["status"] == "POTENTIALLY_ELIGIBLE_FOR_REVIEW"


def test_api_screen_undertrial_missing_fields():
    """Verify screening response for missing fields."""
    payload = {
        "case_state": {
            "workflow_type": "UNDERTRIAL",
            "verified_facts": {
                "is_first_time_offender": True
            }
        }
    }
    response = client.post("/api/agent3/screen", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["agent_result"]["status"] == "FAILED"
    assert "max_imprisonment_days" in data["agent_result"]["missing_information"]


def test_api_screen_undertrial_discrepancy():
    """Verify discrepancy override shifts status to HUMAN_REVIEW_REQUIRED."""
    payload = {
        "case_state": {
            "workflow_type": "UNDERTRIAL",
            "discrepancies": ["CNR mismatch found in database check"],
            "acts_sections": ["IPC Section 379"],
            "verified_facts": {
                "is_first_time_offender": True,
                "max_imprisonment_days": 1095,
                "custody_information": {
                    "custody_duration_days": 400
                }
            }
        }
    }
    response = client.post("/api/agent3/screen", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["agent_result"]["status"] == "SUCCESS"
    screening = data["updated_case_state"]["eligibility_screening"]
    assert screening["status"] == "HUMAN_REVIEW_REQUIRED"
    assert data["updated_case_state"]["human_review_required"] is True
