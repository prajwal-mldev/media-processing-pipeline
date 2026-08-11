import pytest
from unittest.mock import patch
import io
import uuid

# Re-use our test dependencies
from app.db.models import Image

# PNG Magic signature
VALID_PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 50
INVALID_FILE = b'This is completely text data, not an image'

@patch("app.api.endpoints.process_image_task.delay")
def test_upload_missing_file(mock_delay, client):
    response = client.post("/api/v1/images/upload")
    assert response.status_code == 422 # FastAPI validation error for missing form-data

@patch("app.api.endpoints.process_image_task.delay")
def test_upload_unsupported_type(mock_delay, client):
    files = {"file": ("test.txt", INVALID_FILE, "image/png")} # Bad magic byte
    response = client.post("/api/v1/images/upload", files=files)
    assert response.status_code == 400
    assert "Unsupported file format" in response.json()["detail"]
    mock_delay.assert_not_called()

@patch("app.api.endpoints.process_image_task.delay")
def test_upload_valid_image(mock_delay, client, db_session):
    files = {"file": ("test_image.png", VALID_PNG, "image/png")}
    response = client.post("/api/v1/images/upload", files=files)
    
    assert response.status_code == 202
    data = response.json()
    assert "image_id" in data
    assert data["status"] == "pending"
    
    # Check mock was called with ID
    mock_delay.assert_called_once()
    assert mock_delay.call_args[0][0] == data["image_id"]
    
    # Verify DB insertion
    img = db_session.query(Image).filter(Image.id == uuid.UUID(data["image_id"])).first()
    assert img is not None
    assert img.status.value == "pending"

@patch("app.api.endpoints.process_image_task.delay")
def test_upload_exact_duplicate(mock_delay, client, db_session):
    # Upload first
    unique_png = VALID_PNG + b'duplicate_tester'
    files1 = {"file": ("duplicate.png", unique_png, "image/png")}
    resp1 = client.post("/api/v1/images/upload", files=files1)
    assert resp1.status_code == 202
    id1 = resp1.json()["image_id"]
    
    # Upload exact duplicate bytes
    files2 = {"file": ("duplicate_again.png", unique_png, "image/png")}
    resp2 = client.post("/api/v1/images/upload", files=files2)
    assert resp2.status_code == 202
    id2 = resp2.json()["image_id"]
    
    # The IDs should be identical and the task should NOT be delayed a second time
    assert id1 == id2
    assert mock_delay.call_count == 1 # Only called once for the first upload
    
@patch("app.api.endpoints.process_image_task.delay")
@patch("app.api.endpoints.save_upload_file")
def test_upload_size_limit(mock_save, mock_delay, client):
    from app.api.errors import FileTooLargeError
    mock_save.side_effect = FileTooLargeError()
    
    files = {"file": ("huge.png", VALID_PNG, "image/png")}
    response = client.post("/api/v1/images/upload", files=files)
    assert response.status_code == 413
    assert "File too large" in response.json()["error"]
    mock_delay.assert_not_called()
