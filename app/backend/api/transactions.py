from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc
from typing import List, Optional, Dict, Any
from datetime import date, datetime
import os
import uuid
import shutil
from pathlib import Path

from core.database import get_db
from core.auth import get_current_user
from core.middleware import (
    validate_file_type, 
    validate_file_size, 
    secure_filename, 
    save_upload_file,
    validate_file_content
)
from models.user import User
from models.transaction import Transaction
from models.statement_file import StatementFile, ProcessingStatus
from schemas.transaction import (
    TransactionCreate, TransactionUpdate, TransactionResponse, 
    TransactionFilter, SplitTransactionRequest, SplitTransactionResponse
)
from schemas.statement_file import StatementFileResponse
from parsers import ParserFactory
from services.categorization import CategorizationService

router = APIRouter(prefix="/transactions", tags=["transactions"])

# Define upload directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    transaction_data: TransactionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new transaction"""
    # Create transaction
    new_transaction = Transaction(
        user_id=str(current_user.id),
        **transaction_data.dict()
    )
    
    db.add(new_transaction)
    await db.commit()
    await db.refresh(new_transaction)
    
    return new_transaction

@router.get("/", response_model=List[TransactionResponse])
async def get_transactions(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    category: Optional[str] = Query(None),
    merchant: Optional[str] = Query(None),
    min_amount: Optional[float] = Query(None),
    max_amount: Optional[float] = Query(None),
    tags: Optional[List[str]] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get transactions with optional filtering"""
    # Build query conditions
    conditions = [Transaction.user_id == str(current_user.id)]
    
    if start_date:
        conditions.append(Transaction.date >= start_date)
    
    if end_date:
        conditions.append(Transaction.date <= end_date)
    
    if category:
        conditions.append(Transaction.category == category)
    
    if merchant:
        conditions.append(Transaction.normalized_merchant.ilike(f"%{merchant}%"))
    
    if min_amount is not None:
        conditions.append(Transaction.amount >= min_amount)
    
    if max_amount is not None:
        conditions.append(Transaction.amount <= max_amount)
    
    if tags:
        # This is a simplified approach - in a real implementation,
        # you would use JSON functions to check if all tags are present
        for tag in tags:
            conditions.append(func.json_contains(Transaction.tags, f'"{tag}"'))
    
    # Execute query
    query = select(Transaction).where(and_(*conditions)).order_by(desc(Transaction.date)).offset(skip).limit(limit)
    result = await db.execute(query)
    transactions = result.scalars().all()
    
    return transactions

@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific transaction by ID"""
    query = select(Transaction).where(
        and_(
            Transaction.id == transaction_id,
            Transaction.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    transaction = result.scalars().first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    return transaction

@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: str,
    transaction_data: TransactionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a transaction"""
    # Get transaction
    query = select(Transaction).where(
        and_(
            Transaction.id == transaction_id,
            Transaction.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    transaction = result.scalars().first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Update transaction fields
    update_data = transaction_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(transaction, field, value)
    
    await db.commit()
    await db.refresh(transaction)
    
    return transaction

@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a transaction"""
    # Get transaction
    query = select(Transaction).where(
        and_(
            Transaction.id == transaction_id,
            Transaction.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    transaction = result.scalars().first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Delete transaction
    await db.delete(transaction)
    await db.commit()
    
    return None

@router.post("/upload", response_model=List[TransactionResponse])
async def upload_statement_file(
    file: UploadFile = File(...),
    account_name: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload and parse a statement file (CSV, PDF, or OFX)"""
    # Validate file type
    file_ext = validate_file_type(file)
    
    # Validate file size
    validate_file_size(file)
    
    # Create secure filename
    secure_name = secure_filename(file.filename)
    file_path = UPLOAD_DIR / secure_name
    
    # Save file
    save_upload_file(file, file_path)
    
    # Validate file content
    validate_file_content(file_path, file_ext)
    
    # Create statement file record
    statement_file = StatementFile(
        user_id=str(current_user.id),
        original_name=file.filename,
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=os.path.getsize(file_path),
        stored_path=str(file_path),
        parse_status=ProcessingStatus.PENDING
    )
    
    db.add(statement_file)
    await db.commit()
    await db.refresh(statement_file)
    
    # Parse file
    try:
        parser = ParserFactory.get_parser(str(file_path), account_name)
        
        if not parser:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format"
            )
        
        parsed_transactions = parser.parse()
        
        if not parsed_transactions:
            statement_file.parse_status = ProcessingStatus.FAILED
            statement_file.log = "No transactions found in file"
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No transactions found in file"
            )
        
        # Categorize transactions
        categorization_service = CategorizationService(db)
        transactions_to_create = []
        
        for transaction in parsed_transactions:
            # Set user ID and source file ID
            transaction.user_id = str(current_user.id)
            transaction.source_file_id = statement_file.id
            
            # Categorize transaction
            transaction_data = TransactionCreate(
                account_name=transaction.account_name,
                date=transaction.date,
                posted_date=transaction.posted_date,
                raw_description=transaction.raw_description,
                normalized_merchant=transaction.normalized_merchant,
                amount=transaction.amount,
                category=transaction.category,
                subcategory=transaction.subcategory,
                notes=transaction.notes,
                tags=transaction.tags,
                is_recurring=transaction.is_recurring,
                source_file_id=transaction.source_file_id,
                hash=transaction.hash
            )
            
            categorization = await categorization_service.categorize_transaction(
                transaction_data, str(current_user.id)
            )
            
            # Apply categorization
            transaction.category = categorization["category"]
            transaction.subcategory = categorization["subcategory"]
            transaction.normalized_merchant = categorization["merchant"]
            transaction.tags = categorization["tags"]
            
            transactions_to_create.append(transaction)
        
        # Save transactions
        db.add_all(transactions_to_create)
        await db.commit()
        
        # Update statement file status
        statement_file.parse_status = ProcessingStatus.PARSED
        await db.commit()
        
        return transactions_to_create
        
    except Exception as e:
        # Update statement file status
        statement_file.parse_status = ProcessingStatus.FAILED
        statement_file.log = str(e)
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error parsing file: {str(e)}"
        )

@router.post("/{transaction_id}/split", response_model=SplitTransactionResponse)
async def split_transaction(
    transaction_id: str,
    split_data: SplitTransactionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Split a transaction into multiple transactions"""
    # Get original transaction
    query = select(Transaction).where(
        and_(
            Transaction.id == transaction_id,
            Transaction.user_id == str(current_user.id)
        )
    )
    result = await db.execute(query)
    original_transaction = result.scalars().first()
    
    if not original_transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Validate split data
    if len(split_data.splits.amounts) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction must be split into at least 2 parts"
        )
    
    if len(split_data.splits.categories) != len(split_data.splits.amounts):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Number of categories must match number of amounts"
        )
    
    # Check if amounts sum to original amount
    total_split_amount = sum(split_data.splits.amounts)
    if abs(total_split_amount - abs(original_transaction.amount)) > 0.01:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Split amounts must sum to the original transaction amount"
        )
    
    # Create new transactions
    new_transactions = []
    for i, amount in enumerate(split_data.splits.amounts):
        # Determine category
        category = split_data.splits.categories[i]
        
        # Determine subcategory
        subcategory = None
        if split_data.splits.subcategories and i < len(split_data.splits.subcategories):
            subcategory = split_data.splits.subcategories[i]
        
        # Determine merchant
        merchant = original_transaction.normalized_merchant
        if split_data.splits.merchants and i < len(split_data.splits.merchants):
            merchant = split_data.splits.merchants[i]
        
        # Determine notes
        notes = original_transaction.notes
        if split_data.splits.notes and i < len(split_data.splits.notes):
            notes = split_data.splits.notes[i]
        
        # Determine tags
        tags = original_transaction.tags
        if split_data.splits.tags and i < len(split_data.splits.tags):
            tags = split_data.splits.tags[i]
        
        # Create new transaction
        new_transaction = Transaction(
            user_id=str(current_user.id),
            account_name=original_transaction.account_name,
            date=original_transaction.date,
            posted_date=original_transaction.posted_date,
            raw_description=original_transaction.raw_description,
            normalized_merchant=merchant,
            amount=amount if original_transaction.amount > 0 else -amount,
            category=category,
            subcategory=subcategory,
            notes=notes,
            tags=tags,
            source_file_id=original_transaction.source_file_id,
            hash=f"{original_transaction.hash}_{i}",  # Ensure unique hash
            is_recurring=original_transaction.is_recurring
        )
        
        db.add(new_transaction)
        new_transactions.append(new_transaction)
    
    # Delete original transaction
    await db.delete(original_transaction)
    
    # Commit changes
    await db.commit()
    
    # Refresh new transactions
    for transaction in new_transactions:
        await db.refresh(transaction)
    
    return SplitTransactionResponse(
        original_transaction=original_transaction,
        new_transactions=new_transactions
    )