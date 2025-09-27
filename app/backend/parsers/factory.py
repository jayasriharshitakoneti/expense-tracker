import magic
from typing import Optional

from parsers.base import BaseParser
from parsers.csv_parser import CSVParser
from parsers.pdf_parser import PDFParser
from parsers.ofx_parser import OFXParser

class ParserFactory:
    @staticmethod
    def get_parser(file_path: str, account_name: str) -> Optional[BaseParser]:
        """Factory method to get the appropriate parser for a file"""
        try:
            # Get file MIME type
            mime = magic.from_file(file_path, mime=True)
            
            # Based on MIME type, return the appropriate parser
            if mime.startswith('text/') or mime == 'application/csv':
                return CSVParser(file_path, account_name)
            elif mime == 'application/pdf':
                return PDFParser(file_path, account_name)
            elif mime in ['application/xml', 'text/xml'] or file_path.lower().endswith('.ofx'):
                return OFXParser(file_path, account_name)
            else:
                # Try to determine by file extension
                file_ext = file_path.split('.')[-1].lower()
                
                if file_ext == 'csv':
                    return CSVParser(file_path, account_name)
                elif file_ext == 'pdf':
                    return PDFParser(file_path, account_name)
                elif file_ext in ['ofx', 'qfx', 'qbo']:
                    return OFXParser(file_path, account_name)
                else:
                    return None
                    
        except Exception as e:
            print(f"Error determining parser for file {file_path}: {str(e)}")
            return None