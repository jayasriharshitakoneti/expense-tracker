import magic
import re
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from dateutil.parser import parse as parse_date
from xml.etree import ElementTree as ET
import html

from parsers.base import BaseParser
from models.transaction import Transaction

class OFXParser(BaseParser):
    def __init__(self, file_path: str, account_name: str):
        super().__init__(file_path, account_name)
        self.ofx_content = ""
        self.xml_root = None
    
    def validate(self) -> bool:
        """Validate if the file is an OFX file that can be parsed"""
        try:
            # Check file type
            mime = magic.from_file(self.file_path, mime=True)
            if mime not in ['application/xml', 'text/xml', 'text/plain']:
                # OFX files might not have a standard MIME type
                # So we'll also check the content
                pass
            
            # Read the file content
            with open(self.file_path, 'r', encoding='utf-8', errors='ignore') as f:
                self.ofx_content = f.read()
            
            if not self.ofx_content:
                self.add_error("OFX file is empty")
                return False
            
            # Check if it looks like an OFX file
            if not self._is_ofx_format():
                self.add_error("File does not appear to be in OFX format")
                return False
            
            # Parse the OFX content
            self._parse_ofx()
            
            if not self.xml_root:
                self.add_error("Failed to parse OFX content")
                return False
            
            return True
            
        except Exception as e:
            self.add_error(f"Error validating OFX file: {str(e)}")
            return False
    
    def _is_ofx_format(self) -> bool:
        """Check if the content appears to be in OFX format"""
        # Check for OFX header
        ofx_header_pattern = r'OFXHEADER:\d+'
        if re.search(ofx_header_pattern, self.ofx_content):
            return True
        
        # Check for common OFX tags
        ofx_tags = ['<OFX>', '<BANKMSGSRSV1>', '<CREDITCARDMSGSRSV1>', '<STMTTRN>']
        for tag in ofx_tags:
            if tag in self.ofx_content:
                return True
        
        return False
    
    def _parse_ofx(self):
        """Parse the OFX content into XML"""
        try:
            # OFX files can be in SGML or XML format
            # First, try to parse as XML
            try:
                self.xml_root = ET.fromstring(self.ofx_content)
                return
            except ET.ParseError:
                # If XML parsing fails, try to convert SGML to XML
                pass
            
            # Convert SGML to XML
            xml_content = self._convert_sgml_to_xml()
            self.xml_root = ET.fromstring(xml_content)
            
        except Exception as e:
            self.add_error(f"Error parsing OFX content: {str(e)}")
    
    def _convert_sgml_to_xml(self) -> str:
        """Convert OFX SGML format to XML"""
        # This is a simplified conversion - a full implementation would need
        # to handle all the nuances of SGML to XML conversion
        
        # Add XML declaration if missing
        if not self.ofx_content.startswith('<?xml'):
            xml_content = '<?xml version="1.0" encoding="UTF-8"?>\n'
        else:
            xml_content = ""
        
        # Replace SGML tags with XML tags
        # OFX often uses tags without closing tags, like <DTPOSTED>20231101
        # We need to convert these to proper XML tags
        
        # First, decode any HTML entities
        content = html.unescape(self.ofx_content)
        
        # Replace unclosed tags with proper XML tags
        # This is a simplified approach - a full implementation would be more complex
        content = re.sub(r'<([A-Z0-9]+)>([^<\n]+)', r'<\1>\2</\1>', content)
        
        # Ensure the root tag is properly closed
        if '<OFX>' in content and '</OFX>' not in content:
            content += '</OFX>'
        
        xml_content += content
        return xml_content
    
    def parse(self) -> List[Transaction]:
        """Parse the OFX file and return a list of Transaction objects"""
        if not self.validate():
            return []
        
        transactions = []
        
        try:
            # Find all transaction records
            # In OFX, transactions are typically in <STMTTRN> tags
            stmttrn_elements = self.xml_root.findall('.//STMTTRN')
            
            if not stmttrn_elements:
                self.add_error("No transaction records found in OFX file")
                return transactions
            
            # Parse each transaction
            for stmttrn in stmttrn_elements:
                try:
                    # Extract transaction data
                    date_elem = stmttrn.find('DTPOSTED')
                    amount_elem = stmttrn.find('TRNAMT')
                    name_elem = stmttrn.find('NAME')
                    memo_elem = stmttrn.find('MEMO')
                    
                    if date_elem is None or amount_elem is None:
                        self.add_error("Transaction missing required fields")
                        continue
                    
                    # Parse date
                    date_str = date_elem.text
                    date = self._parse_ofx_date(date_str)
                    
                    # Parse amount
                    amount_str = amount_elem.text
                    amount = float(amount_str)
                    
                    # Get description
                    description = ""
                    if name_elem is not None and name_elem.text:
                        description = name_elem.text
                    
                    if memo_elem is not None and memo_elem.text:
                        if description:
                            description += " - " + memo_elem.text
                        else:
                            description = memo_elem.text
                    
                    # Create transaction
                    transaction = self._create_transaction(
                        date=date,
                        raw_description=description,
                        amount=amount
                    )
                    
                    transactions.append(transaction)
                    
                except Exception as e:
                    self.add_error(f"Error parsing OFX transaction: {str(e)}")
                    continue
            
            return transactions
            
        except Exception as e:
            self.add_error(f"Error parsing OFX file: {str(e)}")
            return []
    
    def _parse_ofx_date(self, date_str: str) -> date:
        """Parse OFX date string into datetime.date object"""
        # OFX dates are typically in YYYYMMDD or YYYYMMDDHHMMSS format
        try:
            if len(date_str) >= 8:
                year = int(date_str[0:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                
                # Handle time if present
                if len(date_str) >= 14:
                    hour = int(date_str[8:10])
                    minute = int(date_str[10:12])
                    second = int(date_str[12:14])
                    return datetime(year, month, day, hour, minute, second).date()
                else:
                    return date(year, month, day)
            else:
                raise ValueError(f"Invalid OFX date format: {date_str}")
                
        except Exception as e:
            raise ValueError(f"Unable to parse OFX date {date_str}: {str(e)}")