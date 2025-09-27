import magic
import re
from datetime import datetime, date
from typing import List, Dict, Any, Optional, Tuple
from dateutil.parser import parse as parse_date
import tabula

from parsers.base import BaseParser
from models.transaction import Transaction

class PDFParser(BaseParser):
    def __init__(self, file_path: str, account_name: str):
        super().__init__(file_path, account_name)
        self.tables = []
        self.pdf_text = ""
    
    def validate(self) -> bool:
        """Validate if the file is a PDF file that can be parsed"""
        try:
            # Check file type
            mime = magic.from_file(self.file_path, mime=True)
            if mime != 'application/pdf':
                self.add_error(f"Invalid file type: {mime}")
                return False
            
            # Try to extract text and tables
            self._extract_content()
            
            if not self.tables and not self.pdf_text:
                self.add_error("PDF file contains no extractable tables or text")
                return False
            
            return True
            
        except Exception as e:
            self.add_error(f"Error validating PDF file: {str(e)}")
            return False
    
    def _extract_content(self):
        """Extract tables and text from the PDF"""
        try:
            # Extract tables
            self.tables = tabula.read_pdf(
                self.file_path,
                pages='all',
                multiple_tables=True,
                silent=True
            )
            
            # If no tables found, try to extract text
            if not self.tables:
                # This would normally use PyPDF2 or similar to extract text
                # For now, we'll just note that we couldn't extract tables
                self.add_error("No tables found in PDF")
                
        except Exception as e:
            self.add_error(f"Error extracting content from PDF: {str(e)}")
    
    def parse(self) -> List[Transaction]:
        """Parse the PDF file and return a list of Transaction objects"""
        if not self.validate():
            return []
        
        transactions = []
        
        try:
            # Try to parse tables first
            for table in self.tables:
                table_transactions = self._parse_table(table)
                transactions.extend(table_transactions)
            
            # If no transactions from tables, try to parse text
            if not transactions and self.pdf_text:
                transactions = self._parse_text()
            
            return transactions
            
        except Exception as e:
            self.add_error(f"Error parsing PDF file: {str(e)}")
            return []
    
    def _parse_table(self, table) -> List[Transaction]:
        """Parse a table extracted from the PDF"""
        transactions = []
        
        try:
            # Detect columns
            date_col, desc_col, amount_col = self._detect_table_columns(table)
            
            if not all([date_col, desc_col, amount_col]):
                self.add_error("Could not detect required columns in table")
                return transactions
            
            # Parse each row
            for _, row in table.iterrows():
                try:
                    # Parse date
                    date_str = str(row[date_col])
                    date = self._parse_date(date_str)
                    
                    # Parse amount
                    amount_str = str(row[amount_col])
                    amount = self._parse_amount(amount_str)
                    
                    # Get description
                    description = str(row[desc_col])
                    
                    # Create transaction
                    transaction = self._create_transaction(
                        date=date,
                        raw_description=description,
                        amount=amount
                    )
                    
                    transactions.append(transaction)
                    
                except Exception as e:
                    self.add_error(f"Error parsing table row: {str(e)}")
                    continue
            
            return transactions
            
        except Exception as e:
            self.add_error(f"Error parsing table: {str(e)}")
            return []
    
    def _detect_table_columns(self, table) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """Detect date, description, and amount columns in a table"""
        date_col = None
        desc_col = None
        amount_col = None
        
        # Common column names for date
        date_patterns = [r'date', r'transaction\s*date', r'post\s*date', r'transactiondate']
        # Common column names for description
        desc_patterns = [r'description', r'merchant', r'payee', r'memo', r'details']
        # Common column names for amount
        amount_patterns = [r'amount', r'value', r'debit', r'credit', r'payment']
        
        # Check each column
        for col in table.columns:
            col_str = str(col).lower()
            
            if not date_col and any(re.search(pattern, col_str) for pattern in date_patterns):
                date_col = col
                
            if not desc_col and any(re.search(pattern, col_str) for pattern in desc_patterns):
                desc_col = col
                
            if not amount_col and any(re.search(pattern, col_str) for pattern in amount_patterns):
                amount_col = col
        
        return date_col, desc_col, amount_col
    
    def _parse_text(self) -> List[Transaction]:
        """Parse text extracted from the PDF"""
        transactions = []
        
        try:
            # This is a simplified approach - in a real implementation,
            # you would use more sophisticated NLP techniques to extract
            # transaction information from unstructured text
            
            # Look for transaction patterns in the text
            # Example pattern: MM/DD/YYYY MERCHANT AMOUNT
            transaction_pattern = r'(\d{1,2}/\d{1,2}/\d{4})\s+([^\d]+?)\s+([\d,]+\.\d{2})'
            
            matches = re.findall(transaction_pattern, self.pdf_text)
            
            for match in matches:
                try:
                    date_str, description, amount_str = match
                    
                    # Parse date
                    date = self._parse_date(date_str)
                    
                    # Parse amount
                    amount = self._parse_amount(amount_str)
                    
                    # Clean description
                    description = description.strip()
                    
                    # Create transaction
                    transaction = self._create_transaction(
                        date=date,
                        raw_description=description,
                        amount=amount
                    )
                    
                    transactions.append(transaction)
                    
                except Exception as e:
                    self.add_error(f"Error parsing text transaction: {str(e)}")
                    continue
            
            return transactions
            
        except Exception as e:
            self.add_error(f"Error parsing text: {str(e)}")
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