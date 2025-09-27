from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from uuid import UUID
from decimal import Decimal
from datetime import date, datetime

class TransactionBase(BaseModel):
    account_name: str
    date: date
    posted_date: Optional[date] = None
    raw_description: str
    normalized_merchant: str
    amount: Decimal
    category: str
    subcategory: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    is_recurring: bool = False

class TransactionCreate(TransactionBase):
    source_file_id: Optional[UUID] = None
    hash: str

class TransactionUpdate(BaseModel):
    account_name: Optional[str] = None
    date: Optional[date] = None
    posted_date: Optional[date] = None
    raw_description: Optional[str] = None
    normalized_merchant: Optional[str] = None
    amount: Optional[Decimal] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    is_recurring: Optional[bool] = None

class TransactionResponse(TransactionBase):
    id: UUID
    user_id: UUID
    source_file_id: Optional[UUID] = None
    hash: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class TransactionFilter(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    category: Optional[str] = None
    merchant: Optional[str] = None
    min_amount: Optional[Decimal] = None
    max_amount: Optional[Decimal] = None
    tags: Optional[List[str]] = None

class TransactionSplit(BaseModel):
    amounts: List[Decimal]
    categories: List[str]
    subcategories: Optional[List[Optional[str]]] = None
    merchants: Optional[List[str]] = None
    notes: Optional[List[Optional[str]]] = None
    tags: Optional[List[List[str]]] = None

class SplitTransactionRequest(BaseModel):
    splits: TransactionSplit

class SplitTransactionResponse(BaseModel):
    original_transaction: TransactionResponse
    new_transactions: List[TransactionResponse]