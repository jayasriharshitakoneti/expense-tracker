from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal

class BudgetBase(BaseModel):
    category: str
    month: str  # 'YYYY-MM'
    amount_limit: Decimal

class BudgetCreate(BudgetBase):
    pass

class BudgetUpdate(BaseModel):
    category: Optional[str] = None
    month: Optional[str] = None
    amount_limit: Optional[Decimal] = None

class BudgetResponse(BudgetBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class BudgetStatus(BaseModel):
    category: str
    month: str
    amount_limit: Decimal
    amount_spent: Decimal
    percentage_used: float
    is_over_budget: bool
    remaining_amount: Decimal