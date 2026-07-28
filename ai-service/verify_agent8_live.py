"""
Live HTTP Verification Script for Agent 8 (Escalation & Tracking)
Tests live FastAPI server at http://localhost:8000
"""

import json
import urllib.request
import urllib.error

BASE_URL = "http://localhost:8000"

def post_json(url: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode('utf-8')
            return resp.status, json.loads(body)
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8')
        return e.code, json.loads(body) if body else {}

def get_json(url: str) -> tuple[int, dict]:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode('utf-8')
            return resp.status, json.loads(body)
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8')
        return e.code, json.loads(body) if body else {}

def main():
    print("==========================================================")
    print("  VERIFYING AGENT 8 LIVE ENDPOINTS AT http://localhost:8000")
    print("==========================================================")

    # 1. Test POST /api/tracking
    print("\n1. Testing POST /api/tracking...")
    payload1 = {
        "case_state": {
            "case_id": "NS-LIVE-801",
            "workflow_type": "CITIZEN",
            "case_category": "CONSUMER_DISPUTE",
            "problem_description": "Defective electronic item refund dispute",
            "district": "Chennai",
            "drafts": [
                {
                    "draft_type": "CONSUMER_COMPLAINT",
                    "title": "Legal Notice for Refund"
                }
            ]
        }
    }
    status, res1 = post_json(f"{BASE_URL}/api/tracking", payload1)
    print(f"   Status Code: {status}")
    assert status == 200, f"Failed POST /api/tracking: {res1}"
    print(f"   Agent Name: {res1['agent_result']['agent_name']}")
    print(f"   Agent Status: {res1['agent_result']['status']}")
    print(f"   Tracking Status: {res1['agent_result']['data']['tracking_status']}")
    print("   -> 1. POST /api/tracking VERIFIED [SUCCESS]")

    # 2. Test POST /api/tracking/update-state
    print("\n2. Testing POST /api/tracking/update-state...")
    payload2 = {
        "case_id": "NS-LIVE-801",
        "state": "Submitted",
        "actor": "Citizen User",
        "notes": "Sent notice via registered post."
    }
    status, res2 = post_json(f"{BASE_URL}/api/tracking/update-state", payload2)
    print(f"   Status Code: {status}")
    assert status == 200, f"Failed POST /api/tracking/update-state: {res2}"
    print(f"   Current State: {res2['current_state']}")
    print(f"   Timeline Events Count: {len(res2['timeline'])}")
    print("   -> 2. POST /api/tracking/update-state VERIFIED [SUCCESS]")

    # 3. Test GET /api/tracking/{case_id}
    print("\n3. Testing GET /api/tracking/NS-LIVE-801...")
    status, res3 = get_json(f"{BASE_URL}/api/tracking/NS-LIVE-801")
    print(f"   Status Code: {status}")
    assert status == 200, f"Failed GET /api/tracking/NS-LIVE-801: {res3}"
    print(f"   Fetched Case ID: {res3['case_id']}")
    print(f"   SLA Status: {res3['sla_status']}")
    print(f"   Current State: {res3['current_state']}")
    print("   -> 3. GET /api/tracking/{case_id} VERIFIED [SUCCESS]")

    # 4. Test POST /api/tracking/sla-scan
    print("\n4. Testing POST /api/tracking/sla-scan...")
    status, res4 = post_json(f"{BASE_URL}/api/tracking/sla-scan", {})
    print(f"   Status Code: {status}")
    assert status == 200, f"Failed POST /api/tracking/sla-scan: {res4}"
    print(f"   Reminded: {res4['reminded']}, Escalated: {res4['escalated']}")
    print("   -> 4. POST /api/tracking/sla-scan VERIFIED [SUCCESS]")

    print("\n==========================================================")
    print("  ALL 4 AGENT 8 REST ENDPOINTS VERIFIED 100% SUCCESSFUL!  ")
    print("==========================================================")

if __name__ == "__main__":
    main()
