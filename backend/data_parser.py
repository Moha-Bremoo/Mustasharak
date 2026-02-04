import pandas as pd
import pdfplumber
import re
from datetime import datetime
import json
from typing import List, Dict, Any
import fitz  # PyMuPDF
from PIL import Image
import io
import base64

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

try:
    import tabula
    TABULA_AVAILABLE = True
    print("Tabula-py initialized for table extraction")
except ImportError:
    TABULA_AVAILABLE = False
    print("Warning: tabula-py not available. Install with: pip install tabula-py")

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
            print(f"\n{'='*60}")
            print(f"FILE PARSING")
            print(f"File path: {file_path}")
            print(f"File type received: '{file_type}'")
            print(f"File type (lower): '{file_type.lower()}'")
            print(f"{'='*60}")
            
            if file_type.lower() == 'csv':
                print("Routing to CSV parser")
                return self._parse_csv(file_path)
            elif file_type.lower() == 'pdf':
                print("Routing to PDF parser")
                return self._parse_pdf(file_path, use_cloud_fallback)
            else:
                print(f"ERROR: Unsupported file type: {file_type}")
                raise ValueError(f"Unsupported file type: {file_type}")
        except Exception as e:
            print(f"Error parsing file: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _parse_csv(self, file_path: str) -> List[Dict[str, Any]]:
        """Parse CSV expense file"""
        try:
            # Try multiple encodings for Arabic support
            encodings = ['utf-8-sig', 'utf-8', 'cp1256', 'latin-1']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, on_bad_lines='skip')
                    print(f"CSV loaded successfully with {encoding} encoding")
                    break
                except (UnicodeDecodeError, Exception) as e:
                    if encoding == encodings[-1]:  # Last encoding
                        raise
                    continue
            
            if df is None:
                return []
            
            expenses = []
            
            for _, row in df.iterrows():
                expense = {
                    'date': str(row.get('date', row.get('Date', datetime.now().strftime('%Y-%m-%d')))),
                    'description': str(row.get('description', row.get('Description', 'Unknown'))),
                    'amount': float(row.get('amount', row.get('Amount', 0))),
                    'category': str(row.get('category', row.get('Category', 'Other')))
                }
                expenses.append(expense)
            
            return expenses
        except Exception as e:
            print(f"Error parsing CSV: {e}")
            return []
    
    def _parse_pdf(self, file_path: str, use_cloud_fallback: bool = False) -> List[Dict[str, Any]]:
        """Parse PDF using 4-layer fallback: pdfplumber tables → Tabula → EasyOCR → Gemini Vision"""
        try:
            expenses = []
            
            print(f"\n{'='*60}")
            print(f"HYBRID PDF PARSING: {file_path}")
            print(f"{'='*60}")
            
            # LAYER 1: pdfplumber table extraction (fastest, pure Python)
            print("\n[Layer 1/4] pdfplumber table extraction...")
            try:
                with pdfplumber.open(file_path) as pdf:
                    for page_num, page in enumerate(pdf.pages):
                        tables = page.extract_tables()
                        if tables:
                            print(f"  Page {page_num + 1}: Found {len(tables)} table(s)")
                            for table_idx, table in enumerate(tables):
                                if not table or len(table) < 2:
                                    continue
                                
                                # Detect column headers
                                header_row = table[0]
                                date_col = desc_col = debit_col = credit_col = None
                                
                                for col_idx, header in enumerate(header_row):
                                    if not header:
                                        continue
                                    h = str(header).lower()
                                    if 'date' in h or 'تاريخ' in h:
                                        date_col = col_idx
                                    elif 'detail' in h or 'transaction' in h or 'description' in h or 'تفاصيل' in h:
                                        desc_col = col_idx
                                    elif 'debit' in h or 'مدين' in h:
                                        debit_col = col_idx
                                    elif 'credit' in h or 'دائن' in h:
                                        credit_col = col_idx
                                
                                print(f"  Table {table_idx + 1}: Detected columns - Date:{date_col}, Desc:{desc_col}, Debit:{debit_col}")
                                
                                # Extract data rows
                                for row in table[1:]:  # Skip header
                                    if not row or len(row) < 2:
                                        continue
                                    
                                    # Get description
                                    desc = str(row[desc_col]) if desc_col is not None and desc_col < len(row) else ''
                                    if not desc or desc == 'None' or len(desc.strip()) < 3:
                                        continue
                                    
                                    # Get amount (prefer debit, fallback to credit)
                                    amt_str = ''
                                    if debit_col is not None and debit_col < len(row):
                                        amt_str = str(row[debit_col])
                                    elif credit_col is not None and credit_col < len(row):
                                        amt_str = str(row[credit_col])
                                    
                                    amount = self._parse_amount(amt_str)
                                    if amount <= 0:
                                        continue
                                    
                                    # Get date
                                    date_str = str(row[date_col]) if date_col is not None and date_col < len(row) else ''
                                    date = self._parse_date(date_str) if date_str and date_str != 'None' else datetime.now().strftime('%Y-%m-%d')
                                    
                                    expenses.append({
                                        'date': date,
                                        'description': desc.strip(),
                                        'amount': amount,
                                        'category': 'Other'
                                    })
                                    print(f"    Extracted: {desc[:60]} - {amount} SAR")
            except Exception as e:
                print(f"  pdfplumber table extraction failed: {e}")
                import traceback
                traceback.print_exc()
            
            if len(expenses) >= 3:
                print(f"✓ Layer 1 SUCCESS: {len(expenses)} expenses extracted")
                return expenses
            print(f"  Layer 1: Only {len(expenses)} expenses, trying next layer...")
            
            # LAYER 2: Tabula-py (Java-based, most accurate for tables)
            print("\n[Layer 2/4] Tabula-py extraction...")
            tabula_expenses = self._extract_with_tabula(file_path)
            if tabula_expenses:
                expenses.extend(tabula_expenses)
            
            if len(expenses) >= 3:
                print(f"✓ Layer 2 SUCCESS: {len(expenses)} expenses extracted")
                return expenses
            print(f"  Layer 2: Only {len(expenses)} expenses, trying next layer...")
            
            # LAYER 3: EasyOCR (for scanned/image PDFs)
            print("\n[Layer 3/4] EasyOCR extraction...")
            if EASYOCR_AVAILABLE:
                try:
                    doc = fitz.open(file_path)
                    for page_num in range(min(len(doc), 3)):  # Limit to 3 pages
                        page = doc[page_num]
                        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                        img_data = pix.tobytes("png")
                        results = EASYOCR_READER.readtext(img_data, detail=0)
                        ocr_text = " ".join(results)
                        if ocr_text:
                            page_expenses = self._extract_expenses_from_text(ocr_text)
                            expenses.extend(page_expenses)
                    doc.close()
                except Exception as e:
                    print(f"  EasyOCR failed: {e}")
            else:
                print("  EasyOCR not available")
            
            if len(expenses) >= 3:
                print(f"✓ Layer 3 SUCCESS: {len(expenses)} expenses extracted")
                return expenses
            print(f"  Layer 3: Only {len(expenses)} expenses, trying final layer...")
            
            # LAYER 4: Gemini Vision (AI-powered, handles anything)
            print("\n[Layer 4/4] Gemini Vision AI extraction...")
            if use_cloud_fallback and self.gemini_service:
                vision_expenses = self._parse_pdf_with_gemini_vision(file_path)
                if vision_expenses:
                    expenses.extend(vision_expenses)
                    print(f"✓ Layer 4 SUCCESS: {len(vision_expenses)} expenses from Gemini Vision")
            else:
                print("  Gemini Vision not enabled (use_cloud_fallback=False)")
            
            print(f"\n{'='*60}")
            print(f"FINAL RESULT: {len(expenses)} expenses extracted")
            print(f"{'='*60}")
            return expenses
            
        except Exception as e:
            print(f"Error in PDF parsing: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _extract_with_tabula(self, file_path: str) -> List[Dict[str, Any]]:
        """Extract expenses using Tabula-py (Java-based table extraction)"""
        if not TABULA_AVAILABLE:
            return []
        
        try:
            print("Using Tabula for table extraction...")
            # Extract tables from PDF
            dfs = tabula.read_pdf(file_path, pages='all', multiple_tables=True, silent=True)
            
            all_expenses = []
            for df_idx, df in enumerate(dfs):
                if df.empty:
                    continue
                
                print(f"Table {df_idx + 1}: {len(df)} rows")
                
                # Try to identify columns
                desc_col = None
                amount_col = None
                date_col = None
                
                for col in df.columns:
                    col_lower = str(col).lower()
                    if 'detail' in col_lower or 'transaction' in col_lower or 'description' in col_lower or 'تفاصيل' in col_lower:
                        desc_col = col
                    elif 'debit' in col_lower or 'amount' in col_lower or 'مدين' in col_lower or 'مبلغ' in col_lower:
                        amount_col = col
                    elif 'date' in col_lower or 'تاريخ' in col_lower:
                        date_col = col
                
                # Extract expenses from DataFrame
                for _, row in df.iterrows():
                    try:
                        # Get description
                        desc = str(row[desc_col]) if desc_col and desc_col in row else ''
                        if not desc or desc == 'nan' or len(desc.strip()) < 3:
                            continue
                        
                        # Get amount
                        amount_str = str(row[amount_col]) if amount_col and amount_col in row else ''
                        amount = self._parse_amount(amount_str)
                        if amount <= 0:
                            continue
                        
                        # Get date
                        date_str = str(row[date_col]) if date_col and date_col in row else ''
                        date = self._parse_date(date_str) if date_str and date_str != 'nan' else datetime.now().strftime('%Y-%m-%d')
                        
                        expense = {
                            'date': date,
                            'description': desc.strip(),
                            'amount': amount,
                            'category': 'Other'
                        }
                        all_expenses.append(expense)
                        print(f"  Extracted: {desc[:40]} - {amount} SAR")
                    except Exception as e:
                        continue
            
            print(f"Tabula extraction: {len(all_expenses)} expenses")
            return all_expenses
            
        except Exception as e:
            print(f"Error in Tabula extraction: {e}")
            return []
    
    def _convert_to_csv(self, expenses: List[Dict[str, Any]]) -> str:
        """Convert expenses list to CSV format for better LLM processing"""
        if not expenses:
            return ""
        
        try:
            df = pd.DataFrame(expenses)
            csv_string = df.to_csv(index=False)
            return csv_string
        except Exception as e:
            print(f"Error converting to CSV: {e}")
            return ""
    
    def _parse_pdf_with_gemini_vision(self, file_path: str) -> List[Dict[str, Any]]:
        """Use Gemini Vision API to extract expenses from PDF"""
        try:
            if not self.gemini_service:
                return []
            
            # Convert PDF pages to images
            doc = fitz.open(file_path)
            all_expenses = []
            
            for page_num in range(min(len(doc), 5)):  # Limit to first 5 pages
                page = doc[page_num]
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img_data = pix.tobytes("png")
                img_b64 = base64.b64encode(img_data).decode('utf-8')
                
                # Use Gemini to extract expenses
                page_expenses = self.gemini_service.extract_expenses_from_image(img_b64)
                if page_expenses:
                    all_expenses.extend(page_expenses)
            
            doc.close()
            return all_expenses
            
        except Exception as e:
            print(f"Error in Gemini Vision extraction: {e}")
            return []
    
    def _is_gibberish(self, text: str) -> bool:
        """Check if text is gibberish/binary data"""
        if not text or len(text) < 10:
            return True
        
        # Count non-printable characters
        non_printable = sum(1 for c in text if ord(c) < 32 and c not in '\n\r\t')
        if non_printable / len(text) > 0.3:
            return True
        
        # Check for PDF internal keywords
        pdf_keywords = ['obj', 'endobj', 'stream', 'endstream', '/Type', '/Font']
        if any(keyword in text for keyword in pdf_keywords):
            return True
        
        # Check for excessive special binary characters
        binary_chars = '↑↓←→☺☻♥♦♣♠•◘○◙♂♀♪♫☼►◄↕‼¶§▬↨↑↓→←∟↔▲▼'
        binary_count = sum(1 for c in text if c in binary_chars)
        if binary_count > 10:
            return True
        
        # Check ratio of standard characters
        standard_chars = sum(1 for c in text if c.isalnum() or c.isspace() or c in '.,;:!?-()[]{}')
        if len(text) > 0 and standard_chars / len(text) < 0.6:
            return True
        
        return False
    
    def _extract_expenses_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract expense data from text"""
        expenses = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or len(line) < 5:
                continue
            
            # Skip headers/footers
            if any(skip in line.lower() for skip in ['page', 'صفحة', 'total', 'المجموع']):
                continue
            
            # Look for amount patterns
            amount_matches = re.findall(r'\d+[.,]?\d*', line)
            if not amount_matches:
                continue
            
            # Try to parse amount
            for amt_str in amount_matches:
                amount = self._parse_amount(amt_str)
                if amount > 0:
                    # Extract description (text before amount)
                    desc = re.sub(r'\d+[.,]?\d*', '', line).strip()
                    if len(desc) > 2:
                        expense = {
                            'date': datetime.now().strftime('%Y-%m-%d'),
                            'description': desc,
                            'amount': amount,
                            'category': 'Other'
                        }
                        expenses.append(expense)
                        break
        
        return expenses
    
    def _parse_amount(self, amount_str: str) -> float:
        """Parse amount string to float with robust error handling"""
        try:
            if not amount_str or not isinstance(amount_str, str):
                return 0.0
            
            # Skip if gibberish/binary
            if any(c in amount_str for c in '↑↓←→☺☻♥♦'):
                return 0.0
            
            # Check if mostly digits
            digit_count = sum(1 for c in amount_str if c.isdigit())
            if len(amount_str) > 0 and digit_count / len(amount_str) < 0.3:
                return 0.0
            
            # Clean the string
            cleaned = re.sub(r'[^\d.,]', '', amount_str)
            if not cleaned:
                return 0.0
            
            # Handle multiple dots/commas
            if cleaned.count('.') > 1 or cleaned.count(',') > 1:
                # Extract first valid number
                match = re.search(r'\d+[.,]?\d*', cleaned)
                if match:
                    cleaned = match.group()
            
            # Replace comma with dot
            cleaned = cleaned.replace(',', '.')
            
            # Parse to float
            amount = float(cleaned)
            
            # Filter out account numbers (too many digits)
            if amount > 1000000:  # Likely account number
                return 0.0
            
            # Skip very small amounts
            if 0 < amount < 0.01:
                return 0.0
            
            return abs(amount)
            
        except (ValueError, AttributeError):
            return 0.0
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date string to standard format"""
        try:
            # Try common formats
            for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%d-%m-%Y']:
                try:
                    dt = datetime.strptime(date_str, fmt)
                    return dt.strftime('%Y-%m-%d')
                except:
                    continue
            return datetime.now().strftime('%Y-%m-%d')
        except:
            return datetime.now().strftime('%Y-%m-%d')
    
    def categorize_expenses(self, expenses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Categorize expenses based on description keywords - EXPANDED"""
        categories = {
            'Food': [
                # Arabic
                'مطعم', 'مطاعم', 'طعام', 'أكل', 'مقهى', 'كافيه', 'سوبرماركت', 'بقالة', 'مخبز', 'حلويات',
                # English
                'restaurant', 'food', 'cafe', 'coffee', 'supermarket', 'grocery', 'bakery', 'pizza', 'burger',
                # Merchants
                'البيك', 'الطازج', 'بنده', 'كارفور', 'العثيم', 'التميمي', 'لولو', 'الدانوب', 'ستاربكس',
                'albaik', 'panda', 'carrefour', 'tamimi', 'lulu', 'danube', 'othaim', 'starbucks', 'costa',
                'mcdonalds', 'kfc', 'herfy', 'dunkin', 'pos purchase', 'purchase', 'apple pay', 'debit',
                'online purchase', 'online', 'mada'
            ],
            'Transport': [
                'بنزين', 'وقود', 'تاكسي', 'أوبر', 'كريم', 'مواصلات', 'نقل', 'صيانة', 'موقف',
                'fuel', 'gas', 'petrol', 'taxi', 'uber', 'careem', 'transport', 'car', 'parking',
                'أرامكو', 'شل', 'توتال', 'بترومين', 'aramco', 'shell', 'total', 'petromin'
            ],
            'Shopping': [
                'تسوق', 'شراء', 'متجر', 'مول', 'ملابس', 'shopping', 'store', 'mall', 'buy', 'clothes',
                'سنتربوينت', 'نايس', 'زارا', 'centerpoint', 'nice', 'zara', 'h&m', 'amazon', 'noon'
            ],
            'Entertainment': [
                'ترفيه', 'سينما', 'ألعاب', 'رياضة', 'entertainment', 'cinema', 'movie', 'games', 'gaming',
                'فوكس', 'موفي', 'vox', 'muvi', 'netflix', 'shahid', 'osn', 'playstation'
            ],
            'Utilities': [
                'كهرباء', 'ماء', 'غاز', 'إنترنت', 'هاتف', 'اتصالات', 'فاتورة',
                'electricity', 'water', 'gas', 'internet', 'phone', 'mobile', 'bill', 'utility',
                'stc', 'موبايلي', 'زين', 'mobily', 'zain', 'virgin', 'credit card', 'atm',
                'internal transfer', 'transfer', 'refund', 'refund purchase'
            ],
            'Healthcare': [
                'مستشفى', 'طبيب', 'صيدلية', 'دواء', 'علاج', 'عيادة',
                'hospital', 'doctor', 'pharmacy', 'medicine', 'medical', 'health', 'clinic',
                'النهدي', 'الدواء', 'nahdi', 'aldawaa'
            ],
            'Education': [
                'مدرسة', 'جامعة', 'تعليم', 'كتب', 'دورة', 'تدريب',
                'school', 'university', 'education', 'books', 'course', 'training', 'udemy'
            ]
        }
        
        print(f"\n{'='*60}")
        print(f"CATEGORIZING {len(expenses)} EXPENSES")
        print(f"{'='*60}")
        
        categorized_count = {}
        
        for expense in expenses:
            description = expense.get('description', '').lower()
            expense['category'] = 'Other'  # Default
            
            # Skip if description empty
            if not description or len(description) < 2:
                categorized_count['Other'] = categorized_count.get('Other', 0) + 1
                continue
            
            # Try to match keywords
            matched = False
            for category, keywords in categories.items():
                if any(keyword.lower() in description for keyword in keywords):
                    expense['category'] = category
                    categorized_count[category] = categorized_count.get(category, 0) + 1
                    matched = True
                    break
            
            if not matched:
                categorized_count['Other'] = categorized_count.get('Other', 0) + 1
                # Log first 5 unmatched
                if categorized_count.get('Other', 0) <= 5:
                    print(f"Unmatched: '{description[:80]}'")
        
        print(f"\nCategorization results: {categorized_count}")
        print(f"{'='*60}\n")
        
        return expenses
