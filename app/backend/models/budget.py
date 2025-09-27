from sqlalchemy import Column, String, Numeric, ForeignKey
from sqlalchemy.orm import relationship

from core.database import Base
from models.base import BaseModel

class Budget(Base, BaseModel):
    __tablename__ = "budgets"
    
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    category = Column(String(60), nullable=False)
    month = Column(String(7), nullable=False)  # 'YYYY-MM'
    amount_limit = Column(Numeric(12, 2), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="budgets")