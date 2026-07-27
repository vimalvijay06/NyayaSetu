import httpx
import json

BASE_URL = "http://localhost:8000"

def test_live_endpoints():
    print("\n--- 1. Testing GET /health ---")
    resp = httpx.get(f"{BASE_URL}/health")
    print(f"Status Code: {resp.status_code}")
    print(f"Response: {resp.json()}")
    assert resp.status_code == 200

    print("\n--- 2. Testing POST /api/intake/text (Citizen Example) ---")
    citizen_payload = {
        "text": "My landlord in Pune has not returned my ₹20,000 security deposit. I vacated on 10 June 2026.",
        "language": "en"
    }
    resp = httpx.post(f"{BASE_URL}/api/intake/text", json=citizen_payload, timeout=30.0)
    print(f"Status Code: {resp.status_code}")
    print(f"Response Summary: {json.dumps(resp.json(), indent=2)}")

    print("\n--- 3. Testing POST /api/intake/text (Undertrial Example) ---")
    undertrial_payload = {
        "text": "Custody review for undertrial: CNR MHAH010012342023, FIR 102/2023 at District Court Pune under IPC 379.",
        "language": "en"
    }
    resp = httpx.post(f"{BASE_URL}/api/intake/text", json=undertrial_payload, timeout=30.0)
    print(f"Status Code: {resp.status_code}")
    print(f"Response Summary: {json.dumps(resp.json(), indent=2)}")

if __name__ == "__main__":
    test_live_endpoints()
