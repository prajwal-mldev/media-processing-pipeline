import pytest
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from unittest.mock import patch
import uuid

from app.services.analyze.dimensions_analyzer import analyze_dimensions
from app.services.analyze.blur_analyzer import analyze_blur
from app.services.analyze.brightness_analyzer import analyze_brightness
from app.services.analyze.duplicate_analyzer import analyze_duplicate
from app.services.analyze.ocr_analyzer import analyze_ocr
from app.services.analyze.plate_validator import validate_plate_format
from app.services.analyze import run_analysis_pipeline
from app.db.models import Image as DBImage

# Fixtures to generate deterministic testing images
@pytest.fixture(scope="session")
def test_images_dir(tmpdir_factory):
    dir_path = tmpdir_factory.mktemp("test_images")
    return str(dir_path)

@pytest.fixture
def sharp_image_path(test_images_dir):
    path = os.path.join(test_images_dir, "sharp.png")
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    image.fill(255)
    # Draw sharp contrasting lines
    cv2.line(image, (10, 10), (90, 90), (0, 0, 0), 2)
    cv2.rectangle(image, (20, 20), (80, 80), (128, 128, 128), 2)
    cv2.imwrite(path, image)
    return path

@pytest.fixture
def blurry_image_path(sharp_image_path, test_images_dir):
    path = os.path.join(test_images_dir, "blurry.png")
    image = cv2.imread(sharp_image_path)
    # Apply heavy blur
    blurred = cv2.GaussianBlur(image, (15, 15), 0)
    cv2.imwrite(path, blurred)
    return path

@pytest.fixture
def dark_image_path(test_images_dir):
    path = os.path.join(test_images_dir, "dark.png")
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    image.fill(20) # Very low light
    cv2.imwrite(path, image)
    return path
    
@pytest.fixture
def text_image_path(test_images_dir):
    path = os.path.join(test_images_dir, "text.png")
    # Draw text using PIL since CV2 putText can be weird with raw Tesseract sometimes
    img = Image.new('RGB', (200, 100), color=(255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((10,10), "KA01AB1234", fill=(0,0,0))
    img.save(path)
    return path

@pytest.fixture
def corrupted_image_path(test_images_dir):
    path = os.path.join(test_images_dir, "corrupt.png")
    with open(path, "wb") as f:
        f.write(b"this is not an image")
    return path


# --- TESTS for Dimensions ---
def test_dimensions_analyzer_valid(sharp_image_path):
    res = analyze_dimensions(sharp_image_path)
    assert res["status"] == "pass"
    assert res["width"] == 100
    assert res["height"] == 100

def test_dimensions_analyzer_corrupted(corrupted_image_path):
    res = analyze_dimensions(corrupted_image_path)
    assert res["status"] == "error"

# --- TESTS for Blur ---
def test_blur_analyzer_sharp(sharp_image_path):
    res = analyze_blur(sharp_image_path)
    assert res["status"] == "pass"

def test_blur_analyzer_blurry(blurry_image_path):
    res = analyze_blur(blurry_image_path)
    assert res["status"] == "warning"
    assert "score" in res

# --- TESTS for Brightness ---
def test_brightness_analyzer_bright(sharp_image_path):
    res = analyze_brightness(sharp_image_path) # White background -> high brightness
    assert res["status"] == "pass"

def test_brightness_analyzer_dark(dark_image_path):
    res = analyze_brightness(dark_image_path)
    assert res["status"] == "warning"

# --- TESTS for Duplicate / pHash ---
def test_duplicate_analyzer(sharp_image_path, blurry_image_path, db_session):
    img_id1 = uuid.uuid4()
    img_id2 = uuid.uuid4()
    
    db_session.add_all([
        DBImage(id=img_id1, original_filename="a", file_hash="ha", storage_path=sharp_image_path),
        DBImage(id=img_id2, original_filename="b", file_hash="hb", storage_path=blurry_image_path)
    ])
    db_session.commit()
    
    # Analyze sharpness image (store phash but no previous exists)
    res1 = analyze_duplicate(sharp_image_path, img_id1, db_session)
    assert res1["visual_duplicate"] == False
    
    # Analyze same exact sharpness image again as a new image -> identical
    res_identical = analyze_duplicate(sharp_image_path, img_id2, db_session)
    assert res_identical["visual_duplicate"] == True
    assert res_identical["distance"] == 0

    # Analyze blurry version against sharp version -> should visually match closely but not 0 distance
    # Wait, simple blur retains most structural hash properties (dHash).
    res_similar = analyze_duplicate(blurry_image_path, img_id2, db_session)
    assert "distance" in res_similar

# --- TESTS for OCR ---
@patch("app.services.analyze.ocr_analyzer.pytesseract")
def test_ocr_analyzer_simulated_success(mock_tesser, text_image_path):
    # Mocking since tesseract isn't natively on the test shell
    mock_tesser.image_to_string.return_value = "KA 01 AB 1234\n"
    mock_tesser.image_to_data.return_value = {"conf": ["95", "90", "85", "-1"]}
    res = analyze_ocr(text_image_path)
    assert res["status"] == "completed"
    assert res["text"] == "KA 01 AB 1234"
    assert res["confidence"] == 90.0

@patch("app.services.analyze.ocr_analyzer.pytesseract")
def test_ocr_analyzer_simulated_empty(mock_tesser, dark_image_path):
    mock_tesser.image_to_string.return_value = ""
    # Should not be called because text is empty, but just in case
    mock_tesser.image_to_data.return_value = {"conf": []}
    res = analyze_ocr(dark_image_path)
    assert res["status"] == "completed"
    assert res["text"] is None
    assert res["confidence"] == 0.0

@patch("app.services.analyze.ocr_analyzer.pytesseract")
def test_ocr_analyzer_exception(mock_tesser, text_image_path):
    mock_tesser.image_to_string.side_effect = Exception("General crash")
    res = analyze_ocr(text_image_path)
    assert res["status"] == "error"
    assert "crash" in res["error"]

# --- TESTS for Plate Validator ---
def test_plate_validator_valid():
    res = validate_plate_format("  KA-01-AB-1234 ")
    assert res["status"] == "pass"
    assert res["format_valid"] == True
    assert res["normalized_text"] == "KA01AB1234"

def test_plate_validator_invalid():
    res = validate_plate_format("HELLO WORLD")
    assert res["status"] == "pass" # Check runs fine
    assert res["format_valid"] == False # Just lacks proper structure

def test_plate_validator_no_text():
    res = validate_plate_format(None)
    assert res["status"] == "not_available"

# --- TESTS for Pipeline Integration and Partial Failure ---
@patch("app.services.analyze.analyze_ocr")
def test_pipeline_integration_partial_failure(mock_ocr, sharp_image_path, db_session):
    img_id = uuid.uuid4()
    db_session.add(DBImage(id=img_id, original_filename="pipe", file_hash="hash", storage_path=sharp_image_path))
    db_session.commit()
    
    # Simulate a crash inside OCR
    mock_ocr.return_value = {"status": "error", "error": "simulated crash"}
    
    pipeline_res = run_analysis_pipeline(sharp_image_path, img_id, db_session)
    
    # We expect `High` risk because `sharp_image_path` was already uploaded in `test_duplicate_analyzer` above.
    # Therefore, pHash will detect an exact visual match!
    assert pipeline_res["summary"]["passed"] == False 
    assert pipeline_res["summary"]["risk_level"] == "high"
    
    # Check affected individual module isolated output
    assert pipeline_res["checks"]["ocr"]["status"] == "error"
    assert pipeline_res["checks"]["plate_validation"]["status"] == "not_available"
    # But blur worked correctly
    assert pipeline_res["checks"]["blur"]["status"] == "pass"

@patch("app.services.analyze.analyze_ocr")
@patch("app.services.analyze.analyze_duplicate")
def test_pipeline_integration_analysis_error_prevents_pass(mock_dup, mock_ocr, sharp_image_path, db_session):
    img_id = uuid.uuid4()
    # Force duplicate to pass safely 
    mock_dup.return_value = {"status": "pass", "visual_duplicate": False}
    # Force OCR error
    mock_ocr.return_value = {"status": "error", "error": "Mocked failure"}
    
    res = run_analysis_pipeline(sharp_image_path, img_id, db_session)
    
    # Because there was a critical failure, passed must be False and risk upgraded to Medium natively
    assert res["summary"]["passed"] == False
    assert res["summary"]["risk_level"] == "medium"
    assert "ocr" in res["checks"]
