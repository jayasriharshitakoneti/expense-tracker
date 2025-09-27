import hashlib
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any, Optional
from uuid import uuid4

from models.transaction import Transaction
from models.statement_file import StatementFile

class BaseParser(ABC):
    def __init__(self, file_path: str, account_name: str):
        self.file_path = file_path
        self.account_name = account_name
        self.transactions = []
        self.errors = []
    
    @abstractmethod
    def parse(self) -> List[Transaction]:
        """Parse the file and return a list of Transaction objects"""
        pass
    
    @abstractmethod
    def validate(self) -> bool:
        """Validate if the file can be parsed by this parser"""
        pass
    
    def _generate_transaction_hash(self, date, raw_description, amount) -> str:
        """Generate a unique hash for a transaction to prevent duplicates"""
        hash_data = f"{date}_{raw_description}_{amount}".encode('utf-8')
        return hashlib.sha256(hash_data).hexdigest()
    
    def _create_transaction(
        self,
        date,
        raw_description,
        amount,
        normalized_merchant=None,
        category="Uncategorized",
        subcategory=None,
        notes=None,
        tags=None,
        posted_date=None,
        source_file_id=None
    ) -> Transaction:
        """Create a Transaction object with the given data"""
        if normalized_merchant is None:
            normalized_merchant = raw_description[:120]  # Truncate if needed
        
        transaction_hash = self._generate_transaction_hash(date, raw_description, amount)
        
        return Transaction(
            id=uuid4(),
            user_id="",  # Will be set by the service
            account_name=self.account_name,
            date=date,
            posted_date=posted_date,
            raw_description=raw_description,
            normalized_merchant=normalized_merchant,
            amount=amount,
            category=category,
            subcategory=subcategory,
            notes=notes,
            tags=tags,
            source_file_id=source_file_id,
            hash=transaction_hash,
            is_recurring=False  # Will be determined later
        )
    
    def get_errors(self) -> List[str]:
        """Return any parsing errors"""
        return self.errors
    
    def add_error(self, error: str):
        """Add an error to the errors list"""
        self.errors.append(error)