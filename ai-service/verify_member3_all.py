"""
Master Comprehensive Verification Script for Member 3 (Agents 7, 8, 9).
Verifies:
1. Agent 7 — Legal Aid & Authority Matching Agent
2. Agent 8 — Escalation & Tracking Agent
3. Agent 9 — Explainability & Communication Agent
4. Member 3 End-to-End Orchestrator (/api/case-action)
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def print_header(title):
    print("\n" + "="*60)
    print(f"   {title}")
    print("="*60)

def test_agent7():
    print_header("1. VERIFYING AGENT 7: LEGAL AID & AUTHORITY MATCHING")
    
    # 1.1 Test POST /api/legal-aid (CaseActionPayload)
    p1 = {
        "case_id": "AUTO-VERIFY-AG7-001",
        "user_type": "citizen",
        "case_type": "consumer_complaint",
        "district": "Chennai",
        "state": "Tamil Nadu"
    }
    r1 = client.post("/api/legal-aid", json=p1)
    assert r1.status_code == 200, f"Failed POST /api/legal-aid: {r1.text}"
    d1 = r1.json()
    assert d1["agent_result"]["agent_name"] == "legal_aid_matching_agent"
    assert d1["agent_result"]["status"] == "SUCCESS"
    print("   [OK] POST /api/legal-aid (Direct Payload) -- PASSED [SUCCESS]")
    print(f"        Matched Authority: {d1['updated_case_state']['legal_aid_route']['organisation_name']}")

    # 1.2 Test POST /api/legal-aid/case-state (AgentRequest)
    p2 = {
        "case_state": {
            "case_id": "AUTO-VERIFY-AG7-002",
            "workflow_type": "CITIZEN",
            "case_category": "CONSUMER_DISPUTE",
            "problem_description": "Defective electronics refund dispute",
            "district": "Chennai"
        }
    }
    r2 = client.post("/api/legal-aid/case-state", json=p2)
    assert r2.status_code == 200, f"Failed POST /api/legal-aid/case-state: {r2.text}"
    d2 = r2.json()
    assert d2["agent_result"]["status"] == "SUCCESS"
    print("   [OK] POST /api/legal-aid/case-state (CaseState Pipeline) -- PASSED [SUCCESS]")

    # 1.3 Test POST /api/legal-aid-matching
    r3 = client.post("/api/legal-aid-matching", json=p1)
    assert r3.status_code == 200, f"Failed POST /api/legal-aid-matching: {r3.text}"
    d3 = r3.json()
    assert d3["case_id"] == "AUTO-VERIFY-AG7-001"
    print("   [OK] POST /api/legal-aid-matching (Section 3 Contract) -- PASSED [SUCCESS]")

def test_agent8():
    print_header("2. VERIFYING AGENT 8: ESCALATION & TRACKING")
    
    # 2.1 Process tracking
    p1 = {
        "case_state": {
            "case_id": "AUTO-VERIFY-AG8-001",
            "workflow_type": "CITIZEN",
            "case_category": "RENTAL_DISPUTE",
            "problem_description": "Unreturned security deposit",
            "district": "Madurai"
        }
    }
    r1 = client.post("/api/tracking", json=p1)
    assert r1.status_code == 200, f"Failed POST /api/tracking: {r1.text}"
    print("   [OK] POST /api/tracking -- PASSED [SUCCESS]")

    # 2.2 Update state
    p2 = {
        "case_id": "AUTO-VERIFY-AG8-001",
        "state": "Submitted",
        "actor": "Auto-Test",
        "notes": "Automated pipeline update"
    }
    r2 = client.post("/api/tracking/update-state", json=p2)
    assert r2.status_code == 200, f"Failed POST /api/tracking/update-state: {r2.text}"
    print("   [OK] POST /api/tracking/update-state -- PASSED [SUCCESS]")

    # 2.3 Get tracking
    r3 = client.get("/api/tracking/AUTO-VERIFY-AG8-001")
    assert r3.status_code == 200, f"Failed GET /api/tracking: {r3.text}"
    print("   [OK] GET /api/tracking/{case_id} -- PASSED [SUCCESS]")

    # 2.4 SLA Scan
    r4 = client.post("/api/tracking/sla-scan")
    assert r4.status_code == 200, f"Failed POST /api/tracking/sla-scan: {r4.text}"
    print("   [OK] POST /api/tracking/sla-scan -- PASSED [SUCCESS]")

def test_agent9():
    print_header("3. VERIFYING AGENT 9: EXPLAINABILITY & COMMUNICATION")
    
    # 3.1 Process communication
    p1 = {
        "case_state": {
            "case_id": "AUTO-VERIFY-AG9-001",
            "workflow_type": "CITIZEN",
            "case_category": "SALARY_PF_GRIEVANCE",
            "problem_description": "Salary withheld by employer",
            "district": "Coimbatore"
        }
    }
    r1 = client.post("/api/communication", json=p1)
    assert r1.status_code == 200, f"Failed POST /api/communication: {r1.text}"
    print("   [OK] POST /api/communication -- PASSED [SUCCESS]")

    # 3.2 Notify
    p2 = {
        "case_id": "AUTO-VERIFY-AG9-001",
        "channel": "dashboard",
        "language": "en",
        "explanation_of": "status",
        "context": {"case_id": "AUTO-VERIFY-AG9-001", "state": "Submitted"}
    }
    r2 = client.post("/api/notify", json=p2)
    assert r2.status_code == 200, f"Failed POST /api/notify: {r2.text}"
    print("   [OK] POST /api/notify -- PASSED [SUCCESS]")

def test_e2e_orchestration():
    print_header("4. VERIFYING MEMBER 3 E2E ORCHESTRATOR (AGENT 7 -> 8 -> 9)")
    payload = {
        "case_id": "AUTO-VERIFY-E2E-M3",
        "user_type": "citizen",
        "case_type": "rti",
        "district": "Trichy",
        "priority": "medium",
        "language_preference": "en"
    }
    res = client.post("/api/case-action", json=payload)
    assert res.status_code == 200, f"Failed POST /api/case-action: {res.text}"
    data = res.json()
    assert data["case_id"] == "AUTO-VERIFY-E2E-M3"
    assert "matching" in data
    assert "tracking" in data
    assert "notification" in data
    print("   [OK] POST /api/case-action -- PASSED [SUCCESS]")
    print(f"        Matched Authority: {data['matching']['authority']['name']}")

def run_all():
    print("\n" + "*"*60)
    print("   NYAYASETU -- MEMBER 3 MASTER VERIFICATION SUITE")
    print("*"*60)
    
    test_agent7()
    test_agent8()
    test_agent9()
    test_e2e_orchestration()
    
    print("\n" + "*"*60)
    print("   ALL MEMBER 3 AGENTS (7, 8, 9) VERIFIED 100% PASSED!")
    print("*"*60 + "\n")

if __name__ == "__main__":
    run_all()
