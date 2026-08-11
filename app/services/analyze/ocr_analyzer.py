import pytesseract
from PIL import Image

def analyze_ocr(image_path: str) -> dict:
    try:
        # Before calling OCR, verify backend exists
        try:
            pytesseract.get_tesseract_version()
        except pytesseract.TesseractNotFoundError:
            return {
                "status": "error",
                "error": "Tesseract binary not found on this system.",
                "text": None
            }

        with Image.open(image_path) as img:
            # Extract both raw string and mapped data structures
            text = pytesseract.image_to_string(img).strip()
            
            if not text:
                return {
                    "status": "completed",
                    "text": None,
                    "confidence": 0.0,
                    "limitation": "No readable text detected"
                }
                
            # Extract confidence (0-100 scale on pytesseract)
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            valid_confs = [int(c) for c in data.get("conf", []) if int(c) >= 0]
            
            avg_conf = 0.0
            if valid_confs:
                avg_conf = sum(valid_confs) / len(valid_confs)
                
            return {
                "status": "completed",
                "text": text,
                "confidence": round(avg_conf, 2)
            }
            
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "text": None
        }
