from sqlalchemy.orm import Session
import uuid

from .dimensions_analyzer import analyze_dimensions
from .blur_analyzer import analyze_blur
from .brightness_analyzer import analyze_brightness
from .duplicate_analyzer import analyze_duplicate
from .ocr_analyzer import analyze_ocr
from .plate_validator import validate_plate_format

def run_analysis_pipeline(image_path: str, current_image_id: uuid.UUID, db: Session) -> dict:
    """"""
    # 1. Execute Independent Hooks
    dimensions_result = analyze_dimensions(image_path)
    blur_result = analyze_blur(image_path)
    brightness_result = analyze_brightness(image_path)
    duplicate_result = analyze_duplicate(image_path, current_image_id, db)
    
    ocr_result = analyze_ocr(image_path)
    
    plate_text = ocr_result.get("text")
    if ocr_result.get("status") == "error" or not plate_text:
        plate_result = {
            "status": "not_available",
            "format_valid": False,
            "limitation": "OCR did not provide text to validate"
        }
    else:
        plate_result = validate_plate_format(plate_text)

    # 2. Compile Outputs
    checks = {
        "dimensions": dimensions_result,
        "blur": blur_result,
        "brightness": brightness_result,
        "duplicate": duplicate_result,
        "ocr": ocr_result,
        "plate_validation": plate_result
    }

    # Execute Risk Evaluation Strategy
    issues_detected = 0
    risk_level = "low"
    has_analysis_error = False
    
    for check_name, check_data in checks.items():
        st = check_data.get("status")
        if st in ["warning", "error", "not_available"]:
            issues_detected += 1
            if st in ["error", "not_available"]:
                has_analysis_error = True
    
    # Evaluate Risk Level
    if blur_result.get("status") == "warning" or brightness_result.get("status") == "warning":
        risk_level = "medium"
        
    if has_analysis_error:
        # If critical analysis failed or was unavailable, that inherently means risk is at least medium
        if risk_level == "low":
            risk_level = "medium"
            
    # Overwrite with High Risk criteria
    if duplicate_result.get("visual_duplicate") is True:
        risk_level = "high"
        
    passed = (risk_level == "low") and not has_analysis_error
    
    # 4. Construct JSONB Payload Structure
    return {
        "summary": {
            "passed": passed,
            "risk_level": risk_level,
            "issues_detected": issues_detected
        },
        "checks": checks
    }
