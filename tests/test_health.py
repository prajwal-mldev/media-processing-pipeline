from unittest.mock import MagicMock

def test_health_check_database_available(client):
    # This validates the /health endpoint when DB is successfully injected by conftest
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    
def test_readiness_check_database_unavailable():
    # We must explicitly simulate a database outage to verify it doesn't crash the app
    from fastapi.testclient import TestClient
    from app.main import app
    from app.db.database import get_db

    client = TestClient(app)

    def override_get_db_error():
        mock_session = MagicMock()
        mock_session.execute.side_effect = Exception("DB Connection Lost")
        yield mock_session
        
    app.dependency_overrides[get_db] = override_get_db_error
    
    response = client.get("/readiness")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["database"] == "error"
    
    app.dependency_overrides.clear()
