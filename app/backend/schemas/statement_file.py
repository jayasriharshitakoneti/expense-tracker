from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime
from models.statement_file import ProcessingStatus

class StatementFileBase(BaseModel):
    original_name: str
    mime_type: str
    size_bytes: int
    stored_path: str

class StatementFileCreate(StatementFileBase):
    pass

class StatementFileUpdate(BaseModel):
    parse_status: Optional[ProcessingStatus] = None
    log: Optional[str] = None

class StatementFileResponse(StatementFileBase):
    id: UUID
    user_id: UUID
    parse_status: ProcessingStatus
    log: Optional[str] = None
    uploaded_at: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True