from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "nyayasetu-ai-service"}
    print("GET /health test passed cleanly!")

if __name__ == "__main__":
    test_health()
