from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, Text, Enum
from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .base import BaseModel
import uuid
import enum

class TransactionType(enum.Enum):
    INCOME = "income"
    EXPENSE = "expense"

class Transaction(BaseModel):
    """
    Transaction model for storing financial transactions
    """
    __tablename__ = "transactions"
    
    user_id = Column(CHAR(36), ForeignKey("users.id"), nullable=False)
    category_id = Column(CHAR(36), ForeignKey("categories.id"), nullable=True)
    amount = Column(Numeric(10, 2), nullable=False)
    description = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    transaction_type = Column(Enum(TransactionType), nullable=False)
    transaction_date = Column(DateTime(timezone=True), nullable=False)
    merchant = Column(String(255), nullable=True)
    payment_method = Column(String(100), nullable=True)
    is_recurring = Column(String(100), nullable=True)
    statement_file_id = Column(CHAR(36), ForeignKey("statement_files.id"), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")
    statement_file = relationship("StatementFile", back_populates="transactions")
    
    def __repr__(self):
        return f"<Transaction {self.description} - {self.amount}>"