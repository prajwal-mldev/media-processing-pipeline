import time
import logging
from app.worker.celery_app import celery_app
from app.db.database import SessionLocal
from app.db.models import Image, JobStatus

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, max_retries=3)
def process_image_task(self, image_id: str):
    logger.info(f"Starting processing for image {image_id}")
    
    db = SessionLocal()
    try:
        # 1. Retrieve the image record
        image = db.query(Image).filter(Image.id == image_id).first()
        if not image:
            logger.error(f"Image {image_id} not found in database.")
            return False
            
        if image.status != JobStatus.PENDING:
            logger.warning(f"Image {image_id} is in status {image.status}. Skipping duplicate execution.")
            return True # Already processed or in progress
            
        # 2. Change status PENDING -> PROCESSING
        image.status = JobStatus.PROCESSING
        db.commit()
        
        import time
        start_time = time.time()
        
        # 4. Execute Analysis Pipeline
        logger.info(f"Running analysis pipeline for {image_id}...")
        
        from app.services.analyze import run_analysis_pipeline
        from app.db.models import AnalysisResult
        from sqlalchemy.exc import IntegrityError
        
        image_path = image.storage_path.replace("\\", "/")
        pipeline_output = run_analysis_pipeline(image_path, image.id, db)

        processing_time_ms = (time.time() - start_time) * 1000
        pipeline_output["summary"]["processing_time_ms"] = round(processing_time_ms, 2)
        
        # 5. Persist Results gracefully (handle potential Celery double-execution via IntegrityError)
        try:
            result_record = AnalysisResult(
                image_id=image.id,
                summary=pipeline_output["summary"],
                checks=pipeline_output["checks"]
            )
            db.add(result_record)
            db.flush()
        except IntegrityError:
            db.rollback()
            logger.warning(f"AnalysisResult for {image_id} already exists. Ignoring duplicate insert.")
        
        # 6. Change status PROCESSING -> COMPLETED
        image.status = JobStatus.COMPLETED
        db.commit()
        logger.info(f"Finished processing image {image_id}")
        return True
        
    except Exception as e:
        logger.exception(f"Unexpected error processing image {image_id}")
        db.rollback()
        
        # Fail the job safely
        image = db.query(Image).filter(Image.id == image_id).first()
        if image:
            image.status = JobStatus.FAILED
            image.error_message = str(e)
            db.commit()
            
        # Retry with exponential backoff if it's potentially transient
        raise self.retry(exc=e, countdown=2 ** self.request.retries)
        
    finally:
        db.close()
