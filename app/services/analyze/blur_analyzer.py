import cv2
from app.core.config import settings

def analyze_blur(image_path: str) -> dict:
    try:
        # Load image in grayscale
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError("OpenCV could not read the image")
            
        # Calculate Laplacian variance as a heuristic for sharpness/blur
        # Higher variance = sharper edges
        score = cv2.Laplacian(image, cv2.CV_64F).var()
        
        status = "pass" if score >= settings.BLUR_THRESHOLD else "warning"
        
        return {
            "status": status,
            "score": round(score, 2),
            "threshold": settings.BLUR_THRESHOLD,
            "confidence": min(1.0, score / (settings.BLUR_THRESHOLD * 2)) # Pseudo-confidence mapping
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
