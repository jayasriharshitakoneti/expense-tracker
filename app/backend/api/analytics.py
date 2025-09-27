from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, extract, desc, case
from typing import List, Optional, Dict, Any
from datetime import date, datetime, timedelta
from decimal import Decimal

from core.database import get_db
from core.auth import get_current_user
from models.user import User
from models.transaction import Transaction
from models.budget import Budget
from schemas.analytics import (
    MonthlySummary, CategorySpending, MerchantSpending, 
    RecurringTransaction, AnalyticsResponse, CategorizationPreview
)
from services.categorization import CategorizationService

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/monthly-summary", response_model=List[MonthlySummary])
async def get_monthly_summary(
    months: int = 12,  # Number of months to include
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get monthly summary of income and expenses"""
    # Calculate date range
    end_date = date.today()
    start_date = end_date - timedelta(days=30 * months)
    
    # Get monthly summary
    monthly_summary_query = select(
        extract('year', Transaction.date).label('year'),
        extract('month', Transaction.date).label('month'),
        func.sum(
            case(
                (Transaction.amount >= 0, Transaction.amount),
                else_=0
            )
        ).label('income'),
        func.sum(
            case(
                (Transaction.amount < 0, func.abs(Transaction.amount)),
                else_=0
            )
        ).label('expenses')
    ).where(
        and_(
            Transaction.user_id == str(current_user.id),
            Transaction.date >= start_date,
            Transaction.date <= end_date
        )
    ).group_by(
        extract('year', Transaction.date),
        extract('month', Transaction.date)
    ).order_by(
        extract('year', Transaction.date),
        extract('month', Transaction.date)
    )
    
    result = await db.execute(monthly_summary_query)
    monthly_data = result.all()
    
    # Convert to response format
    monthly_summaries = []
    for data in monthly_data:
        year = int(data.year)
        month = int(data.month)
        income = float(data.income or 0)
        expenses = float(data.expenses or 0)
        net = income - expenses
        
        monthly_summary = MonthlySummary(
            year=year,
            month=month,
            income=income,
            expenses=expenses,
            net=net
        )
        
        monthly_summaries.append(monthly_summary)
    
    return monthly_summaries

@router.get("/category-spending", response_model=List[CategorySpending])
async def get_category_spending(
    months: int = 6,  # Number of months to include
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get spending by category for the specified time period"""
    # Calculate date range
    end_date = date.today()
    start_date = end_date - timedelta(days=30 * months)
    
    # Get category spending
    category_spending_query = select(
        Transaction.category,
        func.sum(func.abs(Transaction.amount)).label('total_amount'),
        func.count(Transaction.id).label('transaction_count')
    ).where(
        and_(
            Transaction.user_id == str(current_user.id),
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.amount < 0  # Only expenses
        )
    ).group_by(Transaction.category).order_by(desc('total_amount'))
    
    result = await db.execute(category_spending_query)
    category_data = result.all()
    
    # Convert to response format
    category_spending_list = []
    for data in category_data:
        category_spending = CategorySpending(
            category=data.category,
            total_amount=float(data.total_amount or 0),
            transaction_count=int(data.transaction_count or 0)
        )
        
        category_spending_list.append(category_spending)
    
    return category_spending_list

@router.get("/merchant-spending", response_model=List[MerchantSpending])
async def get_merchant_spending(
    months: int = 6,  # Number of months to include
    limit: int = 20,  # Number of top merchants to return
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get spending by merchant for the specified time period"""
    # Calculate date range
    end_date = date.today()
    start_date = end_date - timedelta(days=30 * months)
    
    # Get merchant spending
    merchant_spending_query = select(
        Transaction.normalized_merchant,
        func.sum(func.abs(Transaction.amount)).label('total_amount'),
        func.count(Transaction.id).label('transaction_count'),
        func.avg(func.abs(Transaction.amount)).label('average_amount')
    ).where(
        and_(
            Transaction.user_id == str(current_user.id),
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.amount < 0  # Only expenses
        )
    ).group_by(Transaction.normalized_merchant).order_by(desc('total_amount')).limit(limit)
    
    result = await db.execute(merchant_spending_query)
    merchant_data = result.all()
    
    # Convert to response format
    merchant_spending_list = []
    for data in merchant_data:
        merchant_spending = MerchantSpending(
            merchant=data.normalized_merchant,
            total_amount=float(data.total_amount or 0),
            transaction_count=int(data.transaction_count or 0),
            average_amount=float(data.average_amount or 0)
        )
        
        merchant_spending_list.append(merchant_spending)
    
    return merchant_spending_list

@router.get("/recurring-transactions", response_model=List[RecurringTransaction])
async def get_recurring_transactions(
    months: int = 6,  # Number of months to analyze
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Detect and return recurring transactions"""
    # Use categorization service to detect recurring transactions
    categorization_service = CategorizationService(db)
    recurring_transactions = await categorization_service.detect_recurring_transactions(
        str(current_user.id), months
    )
    
    # Convert to response format
    recurring_transaction_list = []
    for data in recurring_transactions:
        recurring_transaction = RecurringTransaction(
            merchant=data["merchant"],
            average_amount=data["average_amount"],
            transaction_count=data["transaction_count"],
            months_detected=data["months_detected"],
            is_consistent=data["is_consistent"]
        )
        
        recurring_transaction_list.append(recurring_transaction)
    
    return recurring_transaction_list

@router.get("/dashboard", response_model=AnalyticsResponse)
async def get_dashboard_analytics(
    months: int = 6,  # Number of months to include
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get comprehensive analytics for the dashboard"""
    # Get monthly summary
    monthly_summaries = await get_monthly_summary(months, db, current_user)
    
    # Get category spending
    category_spending = await get_category_spending(months, db, current_user)
    
    # Get merchant spending
    merchant_spending = await get_merchant_spending(months, 20, db, current_user)
    
    # Get recurring transactions
    recurring_transactions = await get_recurring_transactions(months, db, current_user)
    
    # Calculate current month spending
    now = datetime.now()
    current_month = now.strftime("%Y-%m")
    
    current_month_spending_query = select(
        func.sum(func.abs(Transaction.amount))
    ).where(
        and_(
            Transaction.user_id == str(current_user.id),
            extract('year', Transaction.date) == now.year,
            extract('month', Transaction.date) == now.month,
            Transaction.amount < 0  # Only expenses
        )
    )
    
    current_month_result = await db.execute(current_month_spending_query)
    current_month_spending = float(current_month_result.scalar() or 0)
    
    # Calculate budget status
    budget_status_query = select(
        Budget.category,
        Budget.amount_limit,
        func.sum(func.abs(Transaction.amount)).label('spent')
    ).join(
        Transaction,
        and_(
            Transaction.user_id == Budget.user_id,
            Transaction.category == Budget.category,
            extract('year', Transaction.date) == now.year,
            extract('month', Transaction.date) == now.month,
            Transaction.amount < 0  # Only expenses
        )
    ).where(
        and_(
            Budget.user_id == str(current_user.id),
            Budget.month == current_month
        )
    ).group_by(Budget.category, Budget.amount_limit)
    
    budget_status_result = await db.execute(budget_status_query)
    budget_status_data = budget_status_result.all()
    
    # Calculate budget status
    budget_status = {}
    for data in budget_status_data:
        spent = float(data.spent or 0)
        limit = float(data.amount_limit or 0)
        percentage = (spent / limit * 100) if limit > 0 else 0
        
        budget_status[data.category] = {
            "spent": spent,
            "limit": limit,
            "percentage": percentage,
            "over_budget": spent > limit
        }
    
    # Create response
    analytics_response = AnalyticsResponse(
        monthly_summary=monthly_summaries,
        category_spending=category_spending,
        merchant_spending=merchant_spending,
        recurring_transactions=recurring_transactions,
        current_month_spending=current_month_spending,
        budget_status=budget_status
    )
    
    return analytics_response

@router.get("/categorization-preview", response_model=List[CategorizationPreview])
async def get_categorization_preview(
    limit: int = 20,  # Number of transactions to preview
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a preview of how uncategorized transactions would be categorized"""
    # Get uncategorized transactions
    uncategorized_query = select(Transaction).where(
        and_(
            Transaction.user_id == str(current_user.id),
            Transaction.category == "Uncategorized"
        )
    ).order_by(desc(Transaction.date)).limit(limit)
    
    result = await db.execute(uncategorized_query)
    transactions = result.scalars().all()
    
    # Get categorization preview
    categorization_service = CategorizationService(db)
    preview_data = await categorization_service.get_categorization_preview(
        transactions, str(current_user.id)
    )
    
    # Convert to response format
    categorization_preview_list = []
    for data in preview_data:
        categorization_preview = CategorizationPreview(
            transaction_id=data["transaction_id"],
            raw_description=data["raw_description"],
            current_category=data["current_category"],
            current_merchant=data["current_merchant"],
            suggested_category=data["suggested_category"],
            suggested_merchant=data["suggested_merchant"],
            matched_rule=data["matched_rule"]
        )
        
        categorization_preview_list.append(categorization_preview)
    
    return categorization_preview_list