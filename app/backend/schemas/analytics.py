from pydantic import BaseModel
from typing import List, Dict, Optional
from decimal import Decimal
from datetime import date

class MonthlySummary(BaseModel):
    month: str  # 'YYYY-MM'
    income: Decimal
    expenses: Decimal
    net: Decimal

class CategorySpending(BaseModel):
    category: str
    amount: Decimal
    percentage: float
    transaction_count: int

class MerchantSpending(BaseModel):
    merchant: str
    amount: Decimal
    transaction_count: int

class RecurringTransaction(BaseModel):
    merchant: str
    average_amount: Decimal
    transaction_count: int
    months_detected: List[str]
    is_consistent: bool

class AnalyticsResponse(BaseModel):
    monthly_summary: List[MonthlySummary]
    category_spending: List[CategorySpending]
    top_merchants: List[MerchantSpending]
    recurring_transactions: List[RecurringTransaction]
    
class CategorizationPreview(BaseModel):
    transaction_id: str
    raw_description: str
    current_category: str
    current_merchant: str
    suggested_category: Optional[str] = None
    suggested_merchant: Optional[str] = None
    matched_rule: Optional[str] = None