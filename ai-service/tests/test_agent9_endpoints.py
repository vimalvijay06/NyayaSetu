"""
Verification script for Agent 9 (Explainability & Communication) endpoints.
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def verify_agent_9():
    print("==================================================")
    print("  VERIFYING AGENT 9: EXPLAINABILITY & COMMUNICATION")
    print("==================================================")

    # 1. Test POST /api/communication
    print("\n1. Testing POST /api/communication...")
    payload1 = {
        "case_state": {
            "case_id": "NS-AGENT9-001",
            "workflow_type": "CITIZEN",
            "case_category": "CONSUMER_DISPUTE",
            "problem_description": "Defective refrigerator refund dispute",
            "district": "Chennai",
            "language_preference": "en"
        }
    }
    res1 = client.post("/api/communication", json=payload1)
    assert res1.status_code == 200, f"Expected 200, got {res1.status_code}: {res1.text}"
    data1 = res1.json()
    assert data1["agent_result"]["agent_name"] == "explainability_communication_agent"
    assert data1["agent_result"]["status"] == "SUCCESS"
    print("   -> POST /api/communication PASSED [SUCCESS]")

    # 2. Test POST /api/notify
    print("\n2. Testing POST /api/notify...")
    payload2 = {
        "case_id": "NS-AGENT9-001",
        "channel": "dashboard",
        "language": "en",
        "explanation_of": "status",
        "context": {
            "case_id": "NS-AGENT9-001",
            "state": "Submitted"
        }
    }
    res2 = client.post("/api/notify", json=payload2)
    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}: {res2.text}"
    data2 = res2.json()
    assert data2["case_id"] == "NS-AGENT9-001"
    assert data2["delivery_status"] == "delivered"
    print("   -> POST /api/notify PASSED [SUCCESS]")

    print("\n==================================================")
    print("  ALL AGENT 9 REST ENDPOINTS VERIFIED 100% OK!    ")
    print("==================================================")

if __name__ == "__main__":
    verify_agent_9()
