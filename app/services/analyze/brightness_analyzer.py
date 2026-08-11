import cv2
import numpy as np
from app.core.config import settings

def analyze_brightness(image_path: str) -> dict:
    try:
        image = cv2.imread(image_path, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("OpenCV could not read the image")
            
        # Convert to HSV color space and extract the Value (brightness) channel
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        v_channel = hsv[:,:,2]
        
        score = np.mean(v_channel)
        
        # Check against low-light heuristic
        status = "pass" if score >= settings.BRIGHTNESS_THRESHOLD else "warning"
        
        return {
            "status": status,
            "score": round(score, 2),
            "threshold": settings.BRIGHTNESS_THRESHOLD,
            "confidence": min(1.0, score / 255.0) 
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
