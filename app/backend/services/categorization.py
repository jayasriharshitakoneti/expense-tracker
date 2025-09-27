import re
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import uuid

from models.transaction import Transaction
from models.rule import Rule, MatchType, SignType
from schemas.transaction import TransactionCreate

class CategorizationService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def categorize_transaction(
        self, 
        transaction: TransactionCreate, 
        user_id: str
    ) -> Dict[str, Any]:
        """
        Categorize a transaction based on user-defined rules and patterns.
        Returns a dictionary with the suggested category, merchant, and tags.
        """
        result = {
            "category": transaction.category,
            "subcategory": transaction.subcategory,
            "merchant": transaction.normalized_merchant,
            "tags": transaction.tags,
            "matched_rule": None
        }
        
        # Get user's rules, ordered by priority (ascending)
        rules_query = select(Rule).where(
            and_(
                Rule.user_id == user_id,
                Rule.enabled == True
            )
        ).order_by(Rule.priority)
        
        rules_result = await self.db.execute(rules_query)
        rules = rules_result.scalars().all()
        
        # Apply each rule in order
        for rule in rules:
            if self._rule_matches(rule, transaction):
                # Apply rule transformations
                if rule.set_category:
                    result["category"] = rule.set_category
                
                if rule.set_subcategory:
                    result["subcategory"] = rule.set_subcategory
                
                if rule.set_merchant:
                    result["merchant"] = rule.set_merchant
                
                if rule.set_sign:
                    # If the rule specifies a sign, ensure the amount matches
                    if rule.set_sign == SignType.EXPENSE and transaction.amount > 0:
                        result["amount"] = -abs(transaction.amount)
                    elif rule.set_sign == SignType.INCOME and transaction.amount < 0:
                        result["amount"] = abs(transaction.amount)
                
                if rule.add_tags:
                    if result["tags"] is None:
                        result["tags"] = []
                    
                    # Add new tags that don't already exist
                    for tag in rule.add_tags:
                        if tag not in result["tags"]:
                            result["tags"].append(tag)
                
                result["matched_rule"] = rule.name
                break  # Stop after first matching rule
        
        # If no rule matched, try to categorize based on patterns
        if result["matched_rule"] is None:
            pattern_result = self._categorize_by_pattern(transaction)
            if pattern_result:
                result.update(pattern_result)
        
        return result
    
    def _rule_matches(self, rule: Rule, transaction: TransactionCreate) -> bool:
        """Check if a rule matches a transaction"""
        description = transaction.raw_description.lower()
        pattern = rule.pattern.lower()
        
        if rule.match_type == MatchType.CONTAINS:
            return pattern in description
        
        elif rule.match_type == MatchType.EQUALS:
            return pattern == description
        
        elif rule.match_type == MatchType.STARTS_WITH:
            return description.startswith(pattern)
        
        elif rule.match_type == MatchType.ENDS_WITH:
            return description.endswith(pattern)
        
        elif rule.match_type == MatchType.REGEX:
            try:
                return bool(re.search(pattern, description, re.IGNORECASE))
            except re.error:
                return False
        
        return False
    
    def _categorize_by_pattern(self, transaction: TransactionCreate) -> Optional[Dict[str, Any]]:
        """
        Try to categorize a transaction based on common patterns.
        Returns a dictionary with suggested category, merchant, and tags.
        """
        description = transaction.raw_description.lower()
        
        # Common patterns for categorization
        patterns = [
            # Grocery stores
            {
                "patterns": ["whole foods", "safeway", "kroger", "publix", "walmart", "target", "costco"],
                "category": "Groceries",
                "merchant": None
            },
            # Restaurants
            {
                "patterns": ["mcdonald", "burger king", "starbucks", "subway", "chipotle", "pizza hut"],
                "category": "Dining Out",
                "merchant": None
            },
            # Gas stations
            {
                "patterns": ["shell", "chevron", "exxon", "bp", "marathon", "speedway"],
                "category": "Transportation",
                "subcategory": "Fuel",
                "merchant": None
            },
            # Banks and financial institutions
            {
                "patterns": ["bank fee", "atm fee", "interest charge", "service fee"],
                "category": "Bank Fees",
                "merchant": None
            },
            # Online subscriptions
            {
                "patterns": ["netflix", "hulu", "spotify", "amazon prime", "disney+"],
                "category": "Subscriptions",
                "merchant": None
            },
            # Utilities
            {
                "patterns": ["electric bill", "water bill", "gas bill", "internet bill"],
                "category": "Utilities",
                "merchant": None
            },
            # Income patterns
            {
                "patterns": ["direct deposit", "salary", "payroll", "income"],
                "category": "Income",
                "merchant": None
            }
        ]
        
        # Check each pattern
        for pattern in patterns:
            for keyword in pattern["patterns"]:
                if keyword in description:
                    result = {
                        "category": pattern["category"],
                        "subcategory": pattern.get("subcategory"),
                        "merchant": pattern.get("merchant")
                    }
                    return result
        
        return None
    
    async def get_categorization_preview(
        self, 
        transactions: List[Transaction], 
        user_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get a preview of how transactions would be categorized.
        Returns a list of dictionaries with current and suggested categorization.
        """
        preview = []
        
        for transaction in transactions:
            # Create a TransactionCreate object for categorization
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
            
            # Get categorization suggestions
            categorization = await self.categorize_transaction(transaction_data, user_id)
            
            # Add to preview
            preview.append({
                "transaction_id": str(transaction.id),
                "raw_description": transaction.raw_description,
                "current_category": transaction.category,
                "current_merchant": transaction.normalized_merchant,
                "suggested_category": categorization["category"],
                "suggested_merchant": categorization["merchant"],
                "matched_rule": categorization["matched_rule"]
            })
        
        return preview
    
    async def apply_categorization(
        self, 
        transaction_id: str, 
        user_id: str,
        category: Optional[str] = None,
        subcategory: Optional[str] = None,
        merchant: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Transaction:
        """
        Apply categorization to a transaction.
        Returns the updated transaction.
        """
        # Get the transaction
        transaction_query = select(Transaction).where(
            and_(
                Transaction.id == transaction_id,
                Transaction.user_id == user_id
            )
        )
        
        transaction_result = await self.db.execute(transaction_query)
        transaction = transaction_result.scalars().first()
        
        if not transaction:
            raise ValueError(f"Transaction with ID {transaction_id} not found")
        
        # Update categorization
        if category is not None:
            transaction.category = category
        
        if subcategory is not None:
            transaction.subcategory = subcategory
        
        if merchant is not None:
            transaction.normalized_merchant = merchant
        
        if tags is not None:
            transaction.tags = tags
        
        # Save changes
        await self.db.commit()
        await self.db.refresh(transaction)
        
        return transaction
    
    async def detect_recurring_transactions(
        self, 
        user_id: str,
        months: int = 6
    ) -> List[Dict[str, Any]]:
        """
        Detect recurring transactions for a user.
        Returns a list of dictionaries with recurring transaction information.
        """
        # This is a simplified approach - in a real implementation,
        # you would use more sophisticated algorithms to detect recurring transactions
        
        # Get transactions for the last N months
        from datetime import date, timedelta
        
        end_date = date.today()
        start_date = end_date - timedelta(days=30 * months)
        
        transactions_query = select(Transaction).where(
            and_(
                Transaction.user_id == user_id,
                Transaction.date >= start_date,
                Transaction.date <= end_date
            )
        ).order_by(Transaction.date)
        
        transactions_result = await self.db.execute(transactions_query)
        transactions = transactions_result.scalars().all()
        
        # Group transactions by merchant and amount
        merchant_amount_groups = {}
        
        for transaction in transactions:
            key = (transaction.normalized_merchant, abs(transaction.amount))
            
            if key not in merchant_amount_groups:
                merchant_amount_groups[key] = []
            
            merchant_amount_groups[key].append(transaction)
        
        # Identify recurring transactions
        recurring_transactions = []
        
        for (merchant, amount), group in merchant_amount_groups.items():
            if len(group) >= 2:  # At least 2 transactions to be considered recurring
                # Calculate average amount
                avg_amount = sum(abs(t.amount) for t in group) / len(group)
                
                # Get months detected
                months_detected = list(set(t.date.strftime("%Y-%m") for t in group))
                
                # Check if consistent (same amount each time)
                is_consistent = all(abs(abs(t.amount) - avg_amount) < 0.01 for t in group)
                
                recurring_transactions.append({
                    "merchant": merchant,
                    "average_amount": avg_amount,
                    "transaction_count": len(group),
                    "months_detected": months_detected,
                    "is_consistent": is_consistent
                })
        
        return recurring_transactions