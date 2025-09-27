from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from typing import List, Optional
from uuid import UUID

from core.database import get_db
from core.auth import get_current_user
from models.user import User
from models.rule import Rule
from schemas.rule import RuleCreate, RuleUpdate, RuleResponse, RuleReorder

router = APIRouter(prefix="/rules", tags=["rules"])

@router.post("/", response_model=RuleResponse, status_code=status.HTTP_201_CREATED)
async def create_rule(
    rule_data: RuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new categorization rule"""
    # Create rule
    new_rule = Rule(
        user_id=str(current_user.id),
        **rule_data.dict()
    )
    
    db.add(new_rule)
    await db.commit()
    await db.refresh(new_rule)
    
    return new_rule

@router.get("/", response_model=List[RuleResponse])
async def get_rules(
    skip: int = 0,
    limit: int = 100,
    enabled: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all categorization rules for the current user"""
    # Build query conditions
    conditions = [Rule.user_id == str(current_user.id)]
    
    if enabled is not None:
        conditions.append(Rule.enabled == enabled)
    
    # Execute query
    query = select(Rule).where(and_(*conditions)).order_by(Rule.priority).offset(skip).limit(limit)
    result = await db.execute(query)
    rules = result.scalars().all()
    
    return rules

@router.get("/{rule_id}", response_model=RuleResponse)
async def get_rule(
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific rule by ID"""
    query = select(Rule).where(
        and_(
            Rule.id == rule_id,
            Rule.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    rule = result.scalars().first()
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rule not found"
        )
    
    return rule

@router.put("/{rule_id}", response_model=RuleResponse)
async def update_rule(
    rule_id: str,
    rule_data: RuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a categorization rule"""
    # Get rule
    query = select(Rule).where(
        and_(
            Rule.id == rule_id,
            Rule.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    rule = result.scalars().first()
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rule not found"
        )
    
    # Update rule fields
    update_data = rule_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(rule, field, value)
    
    await db.commit()
    await db.refresh(rule)
    
    return rule

@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a categorization rule"""
    # Get rule
    query = select(Rule).where(
        and_(
            Rule.id == rule_id,
            Rule.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    rule = result.scalars().first()
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rule not found"
        )
    
    # Delete rule
    await db.delete(rule)
    await db.commit()
    
    return None

@router.post("/reorder", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_rules(
    reorder_data: RuleReorder,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Reorder categorization rules by priority"""
    # Validate all rule IDs belong to the current user
    rule_ids = [str(rule_id) for rule_id in reorder_data.rule_ids]
    
    rules_query = select(Rule).where(
        and_(
            Rule.user_id == str(current_user.id),
            Rule.id.in_(rule_ids)
        )
    )
    rules_result = await db.execute(rules_query)
    rules = rules_result.scalars().all()
    
    if len(rules) != len(rule_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more rule IDs are invalid or do not belong to the current user"
        )
    
    # Update priorities
    rules_dict = {str(rule.id): rule for rule in rules}
    
    for index, rule_id in enumerate(rule_ids):
        rule = rules_dict[str(rule_id)]
        rule.priority = index
    
    await db.commit()
    
    return None