from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .base import BaseModel
import uuid

class Category(BaseModel):
    """
    Category model for organizing transactions
    """
    __tablename__ = "categories"
    
    user_id = Column(CHAR(36), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    color = Column(String(7), nullable=True)  # Hex color code
    icon = Column(String(50), nullable=True)
    budget_amount = Column(Numeric(10, 2), nullable=True)
    parent_id = Column(CHAR(36), ForeignKey("categories.id"), nullable=True)
    
    # Relationships
    user = relationship("User", backref="categories")
    transactions = relationship("Transaction", back_populates="category")
    parent = relationship("Category", remote_side=[id], backref="children")
    
    def __repr__(self):
        return f"<Category {self.name}>"