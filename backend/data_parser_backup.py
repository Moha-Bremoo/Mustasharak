import pandas as pd
import pdfplumber
import re
from datetime import datetime
import json
from typing import List, Dict, Any
import fitz  # PyMuPDF
from PIL import Image
import io
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    print("Warning: pytesseract not available. OCR features will be limited.")

try:
    import easyocr
    EASYOCR_READER = easyocr.Reader(['ar', 'en'], gpu=False)
    EASYOCR_AVAILABLE = True
    print("EasyOCR initialized for Arabic and English")
except ImportError:
    EASYOCR_AVAILABLE = False
    print("Warning: easyocr not available.")

class DataParser:
    def __init__(self, gemini_service=None, local_llm_service=None):
        """Initialize the data parser with optional AI services"""
        self.gemini_service = gemini_service
        self.local_llm_service = local_llm_service
        self.expense_patterns = {
            'date': r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}',
            'amount': r'\d+\.?\d*',
            'currency': r'ريال|SAR|SR|ر\.س'
        }
    
    def parse_file(self, file_path: str, file_type: str, use_cloud_fallback: bool = False) -> List[Dict[str, Any]]:
        """Parse expense file based on file type"""
        try:
            if file_type.lower() == 'csv':
                return self._parse_csv(file_path)
            elif file_type.lower() == 'pdf':
                return self._parse_pdf(file_path, use_cloud_fallback)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
        except Exception as e:
            print(f"Error parsing file {file_path}: {e}")
            return []
    
    def _parse_csv(self, file_path: str) -> List[Dict[str, Any]]:
        """Parse CSV expense file"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError("Could not read CSV file with any encoding")
            
            expenses = []
            
            # Common column name mappings
            date_columns = ['date', 'Date', 'DATE', 'تاريخ', 'التاريخ']
            amount_columns = ['amount', 'Amount', 'AMOUNT', 'مبلغ', 'المبلغ', 'value', 'Value']
            description_columns = ['description', 'Description', 'DESCRIPTION', 'وصف', 'الوصف', 'details', 'Details']
            
            # Find actual column names
            date_col = self._find_column(df.columns, date_columns)
            amount_col = self._find_column(df.columns, amount_columns)
            desc_col = self._find_column(df.columns, description_columns)
            
            for _, row in df.iterrows():
                try:
                    expense = {
                        'date': self._parse_date(str(row[date_col]) if date_col else ''),
                        'amount': self._parse_amount(str(row[amount_col]) if amount_col else '0'),
                        'description': str(row[desc_col]) if desc_col else '',
                        'category': 'Unknown'
                    }
                    expenses.append(expense)
                except Exception as e:
                    print(f"Error parsing row: {e}")
                    continue
            
            return expenses
            
        except Exception as e:
            print(f"Error parsing CSV: {e}")
            return []
    
    def _parse_pdf(self, file_path: str, use_cloud_fallback: bool = False) -> List[Dict[str, Any]]:
        """Parse PDF expense file using text extraction and OCR if needed"""
        try:
            expenses = []
            
            # First try pdfplumber for text-based PDFs
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text and len(text.strip()) > 50:  # Has substantial text
                        page_expenses = self._extract_expenses_from_text(text)
                        expenses.extend(page_expenses)
            
            # If no text found or very little, try OCR with PyMuPDF
            if len(expenses) < 3:
                try:
                    doc = fitz.open(file_path)
                    for page_num in range(len(doc)):
                        page = doc[page_num]
                        # Try to extract text first
                        text = page.get_text()
                        if text and len(text.strip()) > 50:
                            page_expenses = self._extract_expenses_from_text(text)
                            expenses.extend(page_expenses)
                        elif TESSERACT_AVAILABLE:
                            # Use OCR for scanned pages
                            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
                            img_data = pix.tobytes("png")
                            img = Image.open(io.BytesIO(img_data))
                            ocr_text = pytesseract.image_to_string(img, lang='ara+eng')
                            if ocr_text:
                                page_expenses = self._extract_expenses_from_text(ocr_text)
                                expenses.extend(page_expenses)
                    doc.close()
                except Exception as e:
                    print(f"Error in OCR processing: {e}")
            
            return expenses
            
        except Exception as e:
            print(f"Error parsing PDF: {e}")
            return []
    
    def _extract_expenses_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract expense data from text using regex patterns - improved"""
        expenses = []
        lines = text.split('\n')
        
        # Filter out header/footer lines and empty lines
        for line in lines:
            line = line.strip()
            if not line or len(line) < 5:
                continue
            
            # Skip common header/footer patterns
            if any(skip in line.lower() for skip in ['page', 'صفحة', 'total', 'المجموع', 'header', 'footer']):
                continue
            
            # Look for patterns that might contain expense data
            # Must have numbers and some text (not just numbers)
            if re.search(r'\d+', line) and re.search(r'[a-zA-Z\u0600-\u06FF]', line):
                expense = self._parse_expense_line(line)
                if expense and expense.get('amount', 0) > 0:
                    expenses.append(expense)
        
        # Remove duplicates based on amount and description
        seen = set()
        unique_expenses = []
        for exp in expenses:
            key = (exp.get('amount', 0), exp.get('description', '')[:50])
            if key not in seen:
                seen.add(key)
                unique_expenses.append(exp)
        
        return unique_expenses
    
    def _parse_expense_line(self, line: str) -> Dict[str, Any]:
        """Parse a single line to extract expense information"""
        try:
            # Extract date
            date_match = re.search(self.expense_patterns['date'], line)
            date_str = date_match.group() if date_match else ''
            
            # Extract amount - improved pattern to handle long numbers and formatted numbers
            # Look for numbers with possible thousands separators (commas, spaces) and decimals
            amount_patterns = [
                r'(\d{1,3}(?:[,\s]\d{3})*(?:\.\d{2})?)',  # Formatted: 1,234.56 or 1 234.56
                r'(\d+\.\d{2})',  # Decimal format: 1234.56
                r'(\d{4,})',  # Long numbers: 1234567890
                r'(\d+\.?\d*)',  # Simple number
            ]
            
            amount_str = '0'
            for pattern in amount_patterns:
                matches = re.findall(pattern, line)
                if matches:
                    # Take the largest number found (likely the amount)
                    amounts = [self._parse_amount(m) for m in matches]
                    if amounts:
                        amount_str = str(max(amounts))
                        break
            
            # Clean description - remove numbers and currency symbols for better categorization
            description = re.sub(r'\d+[,\s\.]*\d*', '', line)
            description = re.sub(r'[ريال|SAR|SR|ر\.س]', '', description)
            description = description.strip()
            
            if not description:
                description = line.strip()
            
            return {
                'date': self._parse_date(date_str),
                'amount': self._parse_amount(amount_str),
                'description': description if description else line.strip(),
                'category': 'Unknown'
            }
        except Exception as e:
            print(f"Error parsing expense line: {e}")
            return None
    
    def _find_column(self, columns: List[str], possible_names: List[str]) -> str:
        """Find the best matching column name"""
        for possible_name in possible_names:
            for col in columns:
                if possible_name.lower() in col.lower() or col.lower() in possible_name.lower():
                    return col
        return columns[0] if columns else None
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date string to standard format"""
        try:
            if not date_str or date_str.strip() == '':
                return datetime.now().strftime('%Y-%m-%d')
            
            # Remove extra whitespace
            date_str = date_str.strip()
            
            # Try different date formats
            formats = [
                '%Y-%m-%d', '%d-%m-%Y', '%m/%d/%Y', '%d/%m/%Y',
                '%Y/%m/%d', '%d.%m.%Y', '%m.%d.%Y'
            ]
            
            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt)
                    return parsed_date.strftime('%Y-%m-%d')
                except ValueError:
                    continue
            
            # If no format matches, return current date
            return datetime.now().strftime('%Y-%m-%d')
            
        except Exception as e:
            print(f"Error parsing date {date_str}: {e}")
            return datetime.now().strftime('%Y-%m-%d')
    
    def _parse_amount(self, amount_str: str) -> float:
        """Parse amount string to float - improved to handle long numbers"""
        try:
            if not amount_str or amount_str.strip() == '':
                return 0.0
            
            # Remove currency symbols, spaces, and extra characters
            cleaned = re.sub(r'[^\d.,]', '', str(amount_str).strip())
            # Remove spaces that might be thousands separators
            cleaned = cleaned.replace(' ', '')
            
            # Handle different decimal separators
            if ',' in cleaned and '.' in cleaned:
                # Both present - determine which is decimal separator
                # Usually the last one is decimal, others are thousands
                parts = cleaned.split('.')
                if len(parts) == 2 and len(parts[1]) <= 2:
                    # Period is decimal separator
                    cleaned = cleaned.replace(',', '')
                else:
                    # Comma might be decimal separator
                    parts = cleaned.split(',')
                    if len(parts) == 2 and len(parts[1]) <= 2:
                        cleaned = cleaned.replace('.', '').replace(',', '.')
                    else:
                        # Remove all commas (thousands separators)
                        cleaned = cleaned.replace(',', '')
            elif ',' in cleaned:
                # Only comma - check if it's decimal or thousands separator
                parts = cleaned.split(',')
                if len(parts) == 2 and len(parts[1]) <= 2:
                    # Likely decimal separator
                    cleaned = cleaned.replace(',', '.')
                else:
                    # Likely thousands separator
                    cleaned = cleaned.replace(',', '')
            
            # Handle very long numbers (account numbers, transaction IDs)
            # If number is too long (>10 digits), it's probably not an amount
            if len(cleaned.replace('.', '')) > 10:
                # Try to extract reasonable amount (last few digits)
                cleaned = cleaned[-10:]
            
            result = float(cleaned)
            
            # Sanity check - amounts should be reasonable (less than 1 million)
            if result > 1000000:
                # Might be account number or transaction ID, skip
                return 0.0
            
            return result
            
        except Exception as e:
            print(f"Error parsing amount {amount_str}: {e}")
            return 0.0
    
    def categorize_expenses(self, expenses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Categorize expenses based on description keywords"""
        categories = {
            'Food': ['مطعم', 'مطاعم', 'طعام', 'أكل', 'مقهى', 'كافيه', 'سوبرماركت', 'بقالة', 'restaurant', 'food', 'cafe', 'supermarket'],
            'Transport': ['بنزين', 'وقود', 'تاكسي', 'أوبر', 'مواصلات', 'نقل', 'fuel', 'taxi', 'uber', 'transport'],
            'Shopping': ['تسوق', 'شراء', 'متجر', 'مول', 'shopping', 'store', 'mall', 'buy'],
            'Entertainment': ['ترفيه', 'سينما', 'ألعاب', 'entertainment', 'cinema', 'games'],
            'Utilities': ['كهرباء', 'ماء', 'غاز', 'إنترنت', 'هاتف', 'electricity', 'water', 'gas', 'internet', 'phone'],
            'Healthcare': ['مستشفى', 'طبيب', 'صيدلية', 'دواء', 'hospital', 'doctor', 'pharmacy', 'medicine'],
            'Education': ['مدرسة', 'جامعة', 'تعليم', 'كتب', 'school', 'university', 'education', 'books']
        }
        
        for expense in expenses:
            description = expense.get('description', '').lower()
            expense['category'] = 'Other'  # Default category
            
            for category, keywords in categories.items():
                if any(keyword.lower() in description for keyword in keywords):
                    expense['category'] = category
                    break
        
        return expenses
