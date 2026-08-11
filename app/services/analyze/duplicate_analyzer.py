import imagehash
from PIL import Image
from sqlalchemy.orm import Session
from app.db.models import Image as DBImage
from app.core.config import settings
import uuid

def analyze_duplicate(image_path: str, current_image_id: uuid.UUID, db: Session) -> dict:
    try:
        # Calculate perceptual hash (dHash detects structural similarities like gradients/edges)
        with Image.open(image_path) as img:
            phash = str(imagehash.dhash(img))
            
        # Store our generated pHash onto this model so others can query it later
        current_img_record = db.query(DBImage).filter(DBImage.id == current_image_id).first()
        if current_img_record:
            current_img_record.phash = phash
            db.commit()

        # O(N) database comparison heuristic inside the limits of this take-home Sandbox
        # In a real system, you would use exact BK-Tree or Postgres pg_similarity plugins against `imagehash` hex logic.
        # Here we manually compute hamming distance using string hex conversion.
        
        all_previous_hashes = db.query(DBImage.id, DBImage.phash).filter(
            DBImage.id != current_image_id, 
            DBImage.phash.isnot(None)
        ).all()
        
        visual_duplicate = False
        min_distance = None
        similarity_score = 1.0 # 1.0 = identical
        
        master_hash = imagehash.hex_to_hash(phash)
        
        for record_id, record_phash in all_previous_hashes:
            try:
                candidate_hash = imagehash.hex_to_hash(record_phash)
                distance = master_hash - candidate_hash
                
                if min_distance is None or distance < min_distance:
                    min_distance = distance
                    
            except ValueError:
                continue
                
        if min_distance is not None:
            # 64 bits total. 1.0 confidence = 0 distance.
            similarity_score = max(0.0, 1.0 - (min_distance / 64.0))
            if min_distance <= settings.PHASH_HAMMING_DISTANCE_THRESHOLD:
                visual_duplicate = True
                
        return {
            "status": "pass",
            "phash": phash,
            "visual_duplicate": visual_duplicate,
            "distance": min_distance,
            "threshold": settings.PHASH_HAMMING_DISTANCE_THRESHOLD,
            "similarity": round(similarity_score, 4)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
