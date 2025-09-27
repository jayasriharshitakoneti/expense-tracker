import pandas as pd
import magic
from datetime import datetime
from typing import List, Dict, Any, Optional
from dateutil.parser import parse as parse_date
import re

from parsers.base import BaseParser
from models.transaction import Transaction

class CSVParser(BaseParser):
    def __init__(self, file_path: str, account_name: str):
        super().__init__(file_path, account_name)
        self.df = None
        self.column_mapping = {}
    
    def validate(self) -> bool:
        """Validate if the file is a CSV file that can be parsed"""
        try:
            # Check file type
            mime = magic.from_file(self.file_path, mime=True)
            if not mime.startswith('text/') and not mime == 'application/csv':
                self.add_error(f"Invalid file type: {mime}")
                return False
            
            # Try to read the CSV
            self.df = pd.read_csv(self.file_path, encoding='utf-8', on_bad_lines='skip')
            
            if self.df.empty:
                self.add_error("CSV file is empty")
                return False
                
            # Check if we have the required columns
            self._detect_columns()
            required_columns = ['date', 'description', 'amount']
            
            for col in required_columns:
                if col not in self.column_mapping:
                    self.add_error(f"Missing required column: {col}")
                    return False
            
            return True
            
        except Exception as e:
            self.add_error(f"Error validating CSV file: {str(e)}")
            return False
    
    def _detect_columns(self):
        """Detect and map CSV columns to our expected format"""
        # Common column names for date
        date_columns = ['date', 'transaction date', 'transactiondate', 'posted date', 'postdate']
        # Common column names for description
        description_columns = ['description', 'merchant', 'payee', 'transaction description', 'memo', 'name']
        # Common column names for amount
        amount_columns = ['amount', 'transaction amount', 'value', 'debit', 'credit', 'withdrawal', 'deposit']
        
        # Find matching columns (case insensitive)
        for col in self.df.columns:
            col_lower = col.lower().strip()
            
            if col_lower in [c.lower() for c in date_columns] and 'date' not in self.column_mapping:
                self.column_mapping['date'] = col
                
            if col_lower in [c.lower() for c in description_columns] and 'description' not in self.column_mapping:
                self.column_mapping['description'] = col
                
            if col_lower in [c.lower() for c in amount_columns] and 'amount' not in self.column_mapping:
                self.column_mapping['amount'] = col
    
    def parse(self) -> List[Transaction]:
        """Parse the CSV file and return a list of Transaction objects"""
        if not self.validate():
            return []
        
        transactions = []
        
        try:
            for _, row in self.df.iterrows():
                try:
                    # Parse date
                    date_str = str(row[self.column_mapping['date']])
                    date = self._parse_date(date_str)
                    
                    # Parse amount
                    amount_str = str(row[self.column_mapping['amount']])
                    amount = self._parse_amount(amount_str)
                    
                    # Get description
                    description = str(row[self.column_mapping['description']])
                    
                    # Create transaction
                    transaction = self._create_transaction(
                        date=date,
                        raw_description=description,
                        amount=amount
                    )
                    
                    transactions.append(transaction)
                    
                except Exception as e:
                    self.add_error(f"Error parsing row: {str(e)}")
                    continue
            
            return transactions
            
        except Exception as e:
            self.add_error(f"Error parsing CSV file: {str(e)}")
            return []
    
    def _parse_date(self, date_str: str):
        """Parse date string into datetime.date object"""
        try:
            # Try to parse with dateutil
            dt = parse_date(date_str)
            return dt.date()
        except Exception:
            # Try common formats
            formats = [
                '%Y-%m-%d',
                '%m/%d/%Y',
                '%d/%m/%Y',
                '%Y/%m/%d',
                '%d-%m-%Y',
                '%m-%d-%Y',
                '%Y%m%d'
            ]
            
            for fmt in formats:
                try:
                    dt = datetime.strptime(date_str, fmt)
                    return dt.date()
                except ValueError:
                    continue
            
            raise ValueError(f"Unable to parse date: {date_str}")
    
    def _parse_amount(self, amount_str: str):
        """Parse amount string into Decimal"""
        # Remove currency symbols and commas
        amount_clean = re.sub(r'[^\d.-]', '', amount_str)
        
        if not amount_clean:
            raise ValueError(f"Invalid amount: {amount_str}")
        
        # Convert to float and then to Decimal
        try:
            amount = float(amount_clean)
            return amount
        except ValueError:
            raise ValueError(f"Unable to parse amount: {amount_str}")