import pytest
import uuid
import datetime
from app.db.models import Image, JobStatus, AnalysisResult

def test_status_endpoint_not_found(client):
    response = client.get(f"/api/v1/images/{uuid.uuid4()}/status")
    assert response.status_code == 404

def test_status_endpoint_found(client, db_session):
    img_id = uuid.uuid4()
    img = Image(
        id=img_id,
        original_filename="test.png",
        storage_path="path/to/test.png",
        file_hash="dummyhash",
        status=JobStatus.PROCESSING
    )
    db_session.add(img)
    db_session.commit()
    
    response = client.get(f"/api/v1/images/{img_id}/status")
    assert response.status_code == 200
    data = response.json()
    assert data["image_id"] == str(img_id)
    assert data["status"] == "processing"
    assert "updated_at" in data

def test_results_endpoint_processing(client, db_session):
    img_id = uuid.uuid4()
    img = Image(
        id=img_id,
        original_filename="test2.png",
        storage_path="path/to/test2.png",
        file_hash="dummyhash2",
        status=JobStatus.PROCESSING
    )
    db_session.add(img)
    db_session.commit()
    
    response = client.get(f"/api/v1/images/{img_id}/results")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Analysis results are not yet available."
    assert data["results"] is None

def test_results_endpoint_completed(client, db_session):
    img_id = uuid.uuid4()
    img = Image(
        id=img_id,
        original_filename="test3.png",
        storage_path="path/to/test3.png",
        file_hash="dummyhash3",
        status=JobStatus.COMPLETED
    )
    db_session.add(img)
    
    result = AnalysisResult(
        image_id=img_id,
        summary={"passed": True, "issues_detected": 0, "risk_level": "low"},
        checks={"blur": {"status": "passed"}}
    )
    db_session.add(result)
    db_session.commit()
    
    response = client.get(f"/api/v1/images/{img_id}/results")
    assert response.status_code == 200
    data = response.json()
    assert data["results"]["summary"]["risk_level"] == "low"
    assert data["results"]["checks"]["blur"]["status"] == "passed"
