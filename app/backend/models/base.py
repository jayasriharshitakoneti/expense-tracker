from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.mysql import CHAR, BINARY
from sqlalchemy.sql import func
import uuid
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class BaseModel(Base):
    """
    Base model for all database models with common fields
    """
    __abstract__ = True
    
    # Use CHAR(36) for UUID storage in MySQL
    id = Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())