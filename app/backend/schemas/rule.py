from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from models.rule import MatchType, SignType

class RuleBase(BaseModel):
    name: str
    match_type: MatchType
    pattern: str
    set_category: Optional[str] = None
    set_subcategory: Optional[str] = None
    set_merchant: Optional[str] = None
    set_sign: Optional[SignType] = None
    add_tags: Optional[List[str]] = None
    priority: int = 100
    enabled: bool = True

class RuleCreate(RuleBase):
    pass

class RuleUpdate(BaseModel):
    name: Optional[str] = None
    match_type: Optional[MatchType] = None
    pattern: Optional[str] = None
    set_category: Optional[str] = None
    set_subcategory: Optional[str] = None
    set_merchant: Optional[str] = None
    set_sign: Optional[SignType] = None
    add_tags: Optional[List[str]] = None
    priority: Optional[int] = None
    enabled: Optional[bool] = None

class RuleResponse(RuleBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class RuleReorder(BaseModel):
    rule_ids: List[UUID]