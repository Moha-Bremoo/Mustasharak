    def _extract_table_from_pdf(self, file_path: str) -> List[Dict[str, Any]]:
        """Extract expenses from PDF tables (for bank statements)"""
        expenses = []
        
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract tables from page
                    tables = page.extract_tables()
                    
                    if not tables:
                        continue
                    
                    print(f"Page {page_num + 1}: Found {len(tables)} tables")
                    
                    for table_idx, table in enumerate(tables):
                        if not table or len(table) < 2:
                            continue
                        
                        # Try to identify column headers
                        header_row = table[0]
                        
                        # Common bank statement column patterns
                        date_col = None
                        desc_col = None
                        debit_col = None
                        credit_col = None
                        balance_col = None
                        
                        # Find columns by keywords
                        for col_idx, header in enumerate(header_row):
                            if not header:
                                continue
                            header_lower = str(header).lower()
                            
                            if 'date' in header_lower or 'تاريخ' in header_lower:
                                date_col = col_idx
                            elif 'description' in header_lower or 'details' in header_lower or 'transaction' in header_lower or 'تفاصيل' in header_lower or 'وصف' in header_lower:
                                desc_col = col_idx
                            elif 'debit' in header_lower or 'withdrawal' in header_lower or 'مدين' in header_lower or 'سحب' in header_lower:
                                debit_col = col_idx
                            elif 'credit' in header_lower or 'deposit' in header_lower or 'دائن' in header_lower or 'إيداع' in header_lower:
                                credit_col = col_idx
                            elif 'balance' in header_lower or 'رصيد' in header_lower:
                                balance_col = col_idx
                        
                        # Extract data rows
                        for row_idx, row in enumerate(table[1:], start=1):
                            if not row or len(row) < 2:
                                continue
                            
                            # Extract values
                            date_val = row[date_col] if date_col is not None and date_col < len(row) else ''
                            desc_val = row[desc_col] if desc_col is not None and desc_col < len(row) else ''
                            debit_val = row[debit_col] if debit_col is not None and debit_col < len(row) else ''
                            credit_val = row[credit_col] if credit_col is not None and credit_col < len(row) else ''
                            
                            # Skip if no description
                            if not desc_val or len(str(desc_val).strip()) < 3:
                                continue
                            
                            # Parse amount (prefer debit, fallback to credit)
                            amount = 0.0
                            if debit_val:
                                amount = self._parse_amount(str(debit_val))
                            elif credit_val:
                                amount = self._parse_amount(str(credit_val))
                            
                            # Skip if amount is 0 or invalid
                            if amount <= 0:
                                continue
                            
                            # Parse date
                            date_str = self._parse_date(str(date_val)) if date_val else datetime.now().strftime('%Y-%m-%d')
                            
                            # Create expense entry
                            expense = {
                                'date': date_str,
                                'description': str(desc_val).strip(),
                                'amount': amount,
                                'category': 'Other'  # Will be categorized later
                            }
                            
                            expenses.append(expense)
                            print(f"  Extracted: {expense['description'][:50]} - {expense['amount']} SAR")
                
                print(f"Table extraction found {len(expenses)} expenses")
                return expenses
                
        except Exception as e:
            print(f"Error in table extraction: {e}")
            import traceback
            traceback.print_exc()
            return []
