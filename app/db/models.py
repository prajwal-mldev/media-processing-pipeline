from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.db.database import Base

class JobStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class Image(Base):
    __tablename__ = "images"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    original_filename = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    file_hash = Column(String, nullable=False, index=True)
    phash = Column(String, nullable=True, index=True) # Used for perceptual hashing similarity

    status = Column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    error_message = Column(String, nullable=True) # Overall job error
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    analysis_result = relationship("AnalysisResult", back_populates="image", uselist=False)

class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(UUID(as_uuid=True), ForeignKey("images.id"), nullable=False, unique=True, index=True)
    
    # We store the structured summary (risk_level, issues_detected, passed)
    summary = Column(JSONB, nullable=False)
    
    # We store the detailed checks module output 
    checks = Column(JSONB, nullable=False)  # Structured results of individual checks

    image = relationship("Image", back_populates="analysis_result")
