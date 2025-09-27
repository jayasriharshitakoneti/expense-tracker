from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Enum
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import relationship
import enum

from core.database import Base
from models.base import BaseModel

class MatchType(enum.Enum):
    CONTAINS = "CONTAINS"
    REGEX = "REGEX"
    EQUALS = "EQUALS"
    STARTS_WITH = "STARTS_WITH"
    ENDS_WITH = "ENDS_WITH"

class SignType(enum.Enum):
    EXPENSE = "EXPENSE"
    INCOME = "INCOME"

class Rule(Base, BaseModel):
    __tablename__ = "rules"
    
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    name = Column(String(120), nullable=False)
    match_type = Column(Enum(MatchType), nullable=False)
    pattern = Column(String(255), nullable=False)
    set_category = Column(String(60), nullable=True)
    set_subcategory = Column(String(60), nullable=True)
    set_merchant = Column(String(120), nullable=True)
    set_sign = Column(Enum(SignType), nullable=True)
    add_tags = Column(JSON, nullable=True)
    priority = Column(Integer, default=100, nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="rules")