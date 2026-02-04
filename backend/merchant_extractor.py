"""
Merchant Extractor Service
Extracts merchant/place names from transaction descriptions
Groups expenses by merchant for better insights
"""
import re
from typing import List, Dict, Any
from collections import defaultdict

class MerchantExtractor:
    def __init__(self):
        """Initialize merchant extractor with known merchant patterns"""
        # Common Saudi merchants and their categories
        self.known_merchants = {
            # Restaurants
            'البيك': 'Food',
            'الطازج': 'Food',
            'ماكدونالدز': 'Food',
            'كنتاكي': 'Food',
            'kfc': 'Food',
            'mcdonalds': 'Food',
            'albaik': 'Food',
            'pizza': 'Food',
            'بيتزا': 'Food',
            'برجر': 'Food',
            'burger': 'Food',
            
            # Supermarkets
            'بنده': 'Food',
            'كارفور': 'Food',
            'العثيم': 'Food',
            'التميمي': 'Food',
            'panda': 'Food',
            'carrefour': 'Food',
            'danube': 'Food',
            'الدانوب': 'Food',
            'لولو': 'Food',
            'lulu': 'Food',
            
            # Cafes
            'ستاربكس': 'Food',
            'starbucks': 'Food',
            'كوستا': 'Food',
            'costa': 'Food',
            'دانكن': 'Food',
            'dunkin': 'Food',
            'نيرفانا': 'Food',
            
            # Gas Stations
            'أرامكو': 'Transport',
            'aramco': 'Transport',
            'شل': 'Transport',
            'shell': 'Transport',
            'توتال': 'Transport',
            'total': 'Transport',
            'بترومين': 'Transport',
            'petromin': 'Transport',
            
            # Shopping
            'سنتربوينت': 'Shopping',
            'centerpoint': 'Shopping',
            'نايس': 'Shopping',
            'nice': 'Shopping',
            'اتش اند ام': 'Shopping',
            'h&m': 'Shopping',
            'زارا': 'Shopping',
            'zara': 'Shopping',
            
            # Entertainment
            'فوكس سينما': 'Entertainment',
            'vox': 'Entertainment',
            'موفي سينما': 'Entertainment',
            'muvi': 'Entertainment',
            
            # Utilities
            'stc': 'Utilities',
            'موبايلي': 'Utilities',
            'mobily': 'Utilities',
            'زين': 'Utilities',
            'zain': 'Utilities',
        }
    
    def extract_merchant_name(self, description: str) -> str:
        """Extract merchant name from transaction description"""
        if not description:
            return "Unknown"
        
        description_lower = description.lower()
        
        # Check for known merchants
        for merchant, category in self.known_merchants.items():
            if merchant.lower() in description_lower:
                return merchant.title()
        
        # Try to extract from common patterns
        # Pattern: "POS PURCHASE - MERCHANT NAME"
        pos_match = re.search(r'pos.*?-\s*([a-zA-Z\u0600-\u06FF\s]+)', description, re.IGNORECASE)
        if pos_match:
            return pos_match.group(1).strip().title()
        
        # Pattern: "MERCHANT NAME - LOCATION"
        location_match = re.search(r'^([a-zA-Z\u0600-\u06FF\s]+)\s*-', description)
        if location_match:
            return location_match.group(1).strip().title()
        
        # If no pattern matches, return first few words
        words = description.split()[:3]
        return ' '.join(words).title() if words else "Unknown"
    
    def group_by_merchant(self, expenses: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Group expenses by merchant and calculate totals"""
        merchant_groups = defaultdict(lambda: {
            'total': 0,
            'count': 0,
            'category': 'Other',
            'transactions': []
        })
        
        for expense in expenses:
            description = expense.get('description', '')
            merchant = self.extract_merchant_name(description)
            amount = expense.get('amount', 0)
            category = expense.get('category', 'Other')
            
            merchant_groups[merchant]['total'] += amount
            merchant_groups[merchant]['count'] += 1
            merchant_groups[merchant]['category'] = category
            merchant_groups[merchant]['transactions'].append({
                'date': expense.get('date'),
                'amount': amount
            })
        
        return dict(merchant_groups)
    
    def get_top_merchants(self, expenses: List[Dict[str, Any]], limit: int = 5) -> List[Dict[str, Any]]:
        """Get top merchants by spending amount"""
        merchant_groups = self.group_by_merchant(expenses)
        
        # Sort by total spending
        sorted_merchants = sorted(
            merchant_groups.items(),
            key=lambda x: x[1]['total'],
            reverse=True
        )
        
        # Format for output
        top_merchants = []
        for merchant_name, data in sorted_merchants[:limit]:
            top_merchants.append({
                'name': merchant_name,
                'category': data['category'],
                'total': round(data['total'], 2),
                'count': data['count'],
                'average_transaction': round(data['total'] / data['count'], 2) if data['count'] > 0 else 0
            })
        
        return top_merchants
    
    def get_merchant_insights(self, expenses: List[Dict[str, Any]]) -> List[str]:
        """Generate insights about merchant spending patterns"""
        insights = []
        top_merchants = self.get_top_merchants(expenses, limit=3)
        
        if not top_merchants:
            return insights
        
        # Top merchant insight
        top = top_merchants[0]
        insights.append(
            f"أكثر مكان صرفت فيه: {top['name']} ({top['total']:.0f} ريال في {top['count']} معاملة)"
        )
        
        # Frequent visits insight
        if top['count'] >= 10:
            insights.append(
                f"زرت {top['name']} {top['count']} مرة. فكر في تقليل الزيارات لتوفير المال"
            )
        
        # High average transaction insight
        if top['average_transaction'] > 100:
            insights.append(
                f"متوسط الصرف في {top['name']}: {top['average_transaction']:.0f} ريال. حاول تقليل المبلغ في كل زيارة"
            )
        
        return insights
