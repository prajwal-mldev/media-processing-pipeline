import re

def validate_plate_format(ocr_text: str) -> dict:
    if not ocr_text:
        return {
            "status": "not_available",
            "format_valid": False,
            "normalized_text": None,
            "limitation": "No OCR text provided to validate"
        }
        
    try:
        # Standardize strings by removing obvious artifacts and spaces
        cleaned = re.sub(r'[^A-Z0-9]', '', ocr_text.upper())
        
        # Regex for generic Indian vehicle registration forms
        # Examples: KA01AB1234, DL3C1234, MH121234
        indian_plate_pattern = re.compile(r'^[A-Z]{2}[0-9]{1,2}[A-Z]{0,2}[0-9]{4}$')
        
        is_valid = bool(indian_plate_pattern.match(cleaned))
        
        # We don't guarantee the vehicle exists, just structured heuristic matching probabilities.
        return {
            "status": "pass",
            "normalized_text": cleaned,
            "format_valid": is_valid,
            "confidence": 0.95 if is_valid else 0.40
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
