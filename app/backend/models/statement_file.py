from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .base import BaseModel
import uuid
import enum

class FileType(enum.Enum):
    CSV = "csv"
    PDF = "pdf"
    OFX = "ofx"
    QIF = "qif"

class ProcessingStatus(enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class StatementFile(BaseModel):
    """
    Statement file model for storing uploaded financial statements
    """
    __tablename__ = "statement_files"
    
    user_id = Column(CHAR(36), ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(Enum(FileType), nullable=False)
    file_size = Column(String(50), nullable=True)
    processing_status = Column(Enum(ProcessingStatus), default=ProcessingStatus.PENDING)
    error_message = Column(Text, nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="statement_files")
    transactions = relationship("Transaction", back_populates="statement_file")
    
    def __repr__(self):
        return f"<StatementFile {self.filename} - {self.processing_status.value}>"