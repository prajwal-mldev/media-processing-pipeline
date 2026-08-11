import uuid
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict
from app.db.models import JobStatus

# Base Error Models
class ErrorResponse(BaseModel):
    error: str
    code: str
    request_id: Optional[str] = None

# Health & Readiness Models
class HealthResponse(BaseModel):
    status: str

class ReadinessResponse(BaseModel):
    status: str
    database: str
    redis: str

# Upload & Status Models
class UploadResponse(BaseModel):
    image_id: uuid.UUID
    status: JobStatus
    message: str

class ImageStatusResponse(BaseModel):
    image_id: uuid.UUID
    status: JobStatus
    updated_at: str

class AnalysisSummary(BaseModel):
    passed: bool
    risk_level: str
    issues_detected: int
    processing_time_ms: Optional[float] = None
    
# Detailed Result Response
class AnalysisResultResponse(BaseModel):
    image_id: uuid.UUID
    status: JobStatus
    message: Optional[str] = None
    results: Optional[Dict[str, Any]] = None # Could be strictly typed, but checks mapping is extensible
    
    model_config = ConfigDict(from_attributes=True)
