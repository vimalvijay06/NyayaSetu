"""
Verification script for Agent 8 (Escalation & Tracking) FastAPI REST Endpoints.
Tests:
1. POST /api/tracking
2. POST /api/tracking/update-state
3. GET  /api/tracking/{case_id}
4. POST /api/tracking/sla-scan
"""

import sys
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def verify_agent_8():
    print("==================================================")
    print("   VERIFYING AGENT 8: ESCALATION & TRACKING      ")
    print("==================================================")
    
    # 1. Test POST /api/tracking (Process CaseState)
    print("\n1. Testing POST /api/tracking (Process Tracking)...")
    payload = {
        "case_state": {
            "case_id": "TEST-AGENT8-001",
            "workflow_type": "CITIZEN",
            "case_category": "CONSUMER_DISPUTE",
            "problem_description": "Defective electronics product refund dispute",
            "district": "Chennai",
            "drafts": [
                {
                    "draft_type": "CONSUMER_COMPLAINT",
                    "title": "Consumer Notice Letter",
                    "content": "Draft notice text content"
                }
            ]
        }
    }
    res1 = client.post("/api/tracking", json=payload)
    assert res1.status_code == 200, f"Expected 200, got {res1.status_code}: {res1.text}"
    data1 = res1.json()
    assert "agent_result" in data1
    assert "updated_case_state" in data1
    agent_res = data1["agent_result"]
    assert agent_res["agent_name"] == "escalation_tracking_agent"
    assert agent_res["status"] == "SUCCESS"
    print("   -> POST /api/tracking PASSED [SUCCESS]")
    print(f"      Status: {agent_res['data']['tracking_status']}")
    print(f"      Timeline events created: {agent_res['data']['timeline_events_count']}")

    # 2. Test POST /api/tracking/update-state (Update State)
    print("\n2. Testing POST /api/tracking/update-state...")
    update_payload = {
        "case_id": "TEST-AGENT8-001",
        "state": "Submitted",
        "actor": "Citizen User",
        "notes": "Complaint letter sent via registered post."
    }
    res2 = client.post("/api/tracking/update-state", json=update_payload)
    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}: {res2.text}"
    snap = res2.json()
    assert snap["case_id"] == "TEST-AGENT8-001"
    assert snap["current_state"] == "Submitted"
    print("   -> POST /api/tracking/update-state PASSED [SUCCESS]")
    print(f"      Current State: {snap['current_state']}")
    print(f"      Total Events in Timeline: {len(snap['timeline'])}")

    # 3. Test GET /api/tracking/{case_id} (Fetch Snapshot)
    print(f"\n3. Testing GET /api/tracking/TEST-AGENT8-001...")
    res3 = client.get("/api/tracking/TEST-AGENT8-001")
    assert res3.status_code == 200, f"Expected 200, got {res3.status_code}: {res3.text}"
    snap_get = res3.json()
    assert snap_get["case_id"] == "TEST-AGENT8-001"
    assert snap_get["current_state"] == "Submitted"
    print("   -> GET /api/tracking/TEST-AGENT8-001 PASSED [SUCCESS]")
    print(f"      SLA Status: {snap_get['sla_status']}")

    # 4. Test POST /api/tracking/sla-scan (Run SLA Scan)
    print("\n4. Testing POST /api/tracking/sla-scan...")
    res4 = client.post("/api/tracking/sla-scan")
    assert res4.status_code == 200, f"Expected 200, got {res4.status_code}: {res4.text}"
    scan_res = res4.json()
    assert "reminded" in scan_res and "escalated" in scan_res
    print("   -> POST /api/tracking/sla-scan PASSED [SUCCESS]")
    print(f"      Scan result: {scan_res}")

    print("\n==================================================")
    print("   ALL AGENT 8 REST ENDPOINTS VERIFIED 100% OK!   ")
    print("==================================================")

if __name__ == "__main__":
    verify_agent_8()
