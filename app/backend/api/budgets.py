from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.sql.functions import sum as sum_
from typing import List, Optional
from datetime import date, datetime
from decimal import Decimal

from core.database import get_db
from core.auth import get_current_user
from models.user import User
from models.budget import Budget
from models.transaction import Transaction
from schemas.budget import BudgetCreate, BudgetUpdate, BudgetResponse, BudgetStatus

router = APIRouter(prefix="/budgets", tags=["budgets"])

@router.post("/", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
async def create_budget(
    budget_data: BudgetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new budget"""
    # Check if budget already exists for this category and month
    existing_budget_query = select(Budget).where(
        and_(
            Budget.user_id == str(current_user.id),
            Budget.category == budget_data.category,
            Budget.month == budget_data.month
        )
    )
    existing_budget_result = await db.execute(existing_budget_query)
    existing_budget = existing_budget_result.scalars().first()
    
    if existing_budget:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Budget already exists for this category and month"
        )
    
    # Create budget
    new_budget = Budget(
        user_id=str(current_user.id),
        **budget_data.dict()
    )
    
    db.add(new_budget)
    await db.commit()
    await db.refresh(new_budget)
    
    return new_budget

@router.get("/", response_model=List[BudgetResponse])
async def get_budgets(
    month: Optional[str] = None,  # Format: 'YYYY-MM'
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all budgets for the current user"""
    # Build query conditions
    conditions = [Budget.user_id == str(current_user.id)]
    
    if month:
        conditions.append(Budget.month == month)
    
    if category:
        conditions.append(Budget.category == category)
    
    # Execute query
    query = select(Budget).where(and_(*conditions)).offset(skip).limit(limit)
    result = await db.execute(query)
    budgets = result.scalars().all()
    
    return budgets

@router.get("/{budget_id}", response_model=BudgetResponse)
async def get_budget(
    budget_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific budget by ID"""
    query = select(Budget).where(
        and_(
            Budget.id == budget_id,
            Budget.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    budget = result.scalars().first()
    
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found"
        )
    
    return budget

@router.put("/{budget_id}", response_model=BudgetResponse)
async def update_budget(
    budget_id: str,
    budget_data: BudgetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a budget"""
    # Get budget
    query = select(Budget).where(
        and_(
            Budget.id == budget_id,
            Budget.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    budget = result.scalars().first()
    
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found"
        )
    
    # If updating category or month, check for conflicts
    if budget_data.category is not None and budget_data.category != budget.category:
        month_to_check = budget_data.month if budget_data.month is not None else budget.month
        
        existing_budget_query = select(Budget).where(
            and_(
                Budget.user_id == str(current_user.id),
                Budget.category == budget_data.category,
                Budget.month == month_to_check,
                Budget.id != budget_id
            )
        )
        existing_budget_result = await db.execute(existing_budget_query)
        existing_budget = existing_budget_result.scalars().first()
        
        if existing_budget:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Budget already exists for this category and month"
            )
    
    # Update budget fields
    update_data = budget_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(budget, field, value)
    
    await db.commit()
    await db.refresh(budget)
    
    return budget

@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(
    budget_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a budget"""
    # Get budget
    query = select(Budget).where(
        and_(
            Budget.id == budget_id,
            Budget.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    budget = result.scalars().first()
    
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found"
        )
    
    # Delete budget
    await db.delete(budget)
    await db.commit()
    
    return None

@router.get("/status/{month}", response_model=List[BudgetStatus])
async def get_budget_status(
    month: str,  # Format: 'YYYY-MM'
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get budget status for a specific month"""
    # Get all budgets for the month
    budgets_query = select(Budget).where(
        and_(
            Budget.user_id == str(current_user.id),
            Budget.month == month
        )
    )
    budgets_result = await db.execute(budgets_query)
    budgets = budgets_result.scalars().all()
    
    # Get spending for each budget category
    budget_statuses = []
    
    for budget in budgets:
        # Calculate spending for this category in the month
        year, month_num = map(int, month.split('-'))
        
        spending_query = select(func.sum_(func.abs(Transaction.amount))).where(
            and_(
                Transaction.user_id == str(current_user.id),
                Transaction.category == budget.category,
                func.extract('year', Transaction.date) == year,
                func.extract('month', Transaction.date) == month_num,
                Transaction.amount < 0  # Only expenses
            )
        )
        spending_result = await db.execute(spending_query)
        amount_spent = spending_result.scalar() or Decimal('0.00')
        
        # Calculate percentage used
        if budget.amount_limit > 0:
            percentage_used = float(amount_spent / budget.amount_limit * 100)
        else:
            percentage_used = 0.0
        
        # Determine if over budget
        is_over_budget = amount_spent > budget.amount_limit
        
        # Calculate remaining amount
        remaining_amount = budget.amount_limit - amount_spent
        
        # Create budget status
        budget_status = BudgetStatus(
            category=budget.category,
            month=budget.month,
            amount_limit=budget.amount_limit,
            amount_spent=amount_spent,
            percentage_used=percentage_used,
            is_over_budget=is_over_budget,
            remaining_amount=remaining_amount
        )
        
        budget_statuses.append(budget_status)
    
    return budget_statuses