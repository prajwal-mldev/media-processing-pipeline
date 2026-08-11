from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import Image, JobStatus, AnalysisResult
from app.services.storage import save_upload_file
from app.worker.tasks import process_image_task
from app.api.schemas import UploadResponse, ImageStatusResponse, AnalysisResultResponse
from app.api.errors import ImageNotFoundError, FileTooLargeError

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024 # 10 MB

@router.post("/upload", status_code=status.HTTP_202_ACCEPTED, response_model=UploadResponse)
def upload_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # 1. Validate existence and basic type
    if not file:
        raise HTTPException(status_code=400, detail="No file uploaded")
        
    if not file.filename:
        raise HTTPException(status_code=400, detail="File must have a filename")

    # 2. Extract magic bytes to securely validate actual file type
    magic_bytes = file.file.read(2048)
    file.file.seek(0)
    
    import filetype
    kind = filetype.guess(magic_bytes)
    if kind is None or kind.mime not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(status_code=400, detail="Unsupported file format. Use JPEG, PNG, or WEBP.")

    # 3. Save locally & hash. Stream size limit (10MB) is enforced safely during write.
    storage_meta = save_upload_file(file)

    file_hash = storage_meta["sha256"]

    # 4. Check for Identical Duplicates using SHA-256
    existing_image = db.query(Image).filter(Image.file_hash == file_hash).first()
    if existing_image:
        # If perfect match found, return the existing job id deterministically
        import os
        os.remove(storage_meta["storage_path"]) # Remove duplicate physical file
        return {
            "image_id": existing_image.id,
            "status": existing_image.status,
            "message": "Exact duplicate found. Returning existing job."
        }

    # 5. Create Database record and Trigger Celery
    try:
        db_image = Image(
            original_filename=file.filename,
            storage_path=storage_meta["storage_path"],
            file_hash=file_hash,
            status=JobStatus.PENDING
        )
        db.add(db_image)
        db.commit()
        db.refresh(db_image)

        # 6. Enqueue Celery Task
        process_image_task.delay(str(db_image.id))
    except Exception as e:
        db.rollback()
        import os
        if os.path.exists(storage_meta["storage_path"]):
            os.remove(storage_meta["storage_path"])
        raise e

    return {
        "image_id": db_image.id,
        "status": JobStatus.PENDING,
        "message": "Image queued for processing."
    }

import uuid

@router.get("/{image_id}/status", response_model=ImageStatusResponse)
def get_image_status(image_id: uuid.UUID, db: Session = Depends(get_db)):
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise ImageNotFoundError()
        
    return {
        "image_id": image.id,
        "status": image.status,
        "updated_at": (image.updated_at or image.created_at).isoformat()
    }

@router.get("/{image_id}/results", response_model=AnalysisResultResponse)
def get_image_results(image_id: uuid.UUID, db: Session = Depends(get_db)):
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise ImageNotFoundError()
        
    if image.status != JobStatus.COMPLETED:
        # If failed, safe response includes error context without stack traces.
        msg = "Analysis results are not yet available."
        if image.status == JobStatus.FAILED:
            msg = f"Job failed processing internally: {image.error_message or 'Unknown error'}"
        return {
            "image_id": image.id,
            "status": image.status,
            "message": msg,
            "results": None
        }
        
    results = db.query(AnalysisResult).filter(AnalysisResult.image_id == image_id).first()
    return {
        "image_id": image.id,
        "status": image.status,
        "message": "Results retrieved successfully.",
        "results": {
            "summary": results.summary if results else None,
            "checks": results.checks if results else None
        }
    }
