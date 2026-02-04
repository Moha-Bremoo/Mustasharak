"""
Google Maps Cheaper Alternatives Service
Finds cheaper alternatives for top spending locations using Gemini API
"""
import os
from typing import List, Dict, Any
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

class MapsAlternativesService:
    def __init__(self):
        """Initialize Maps Alternatives Service with Gemini API"""
        self.api_key = os.getenv('GEMINI_API_KEY')
        self.model = None
        
        if self.api_key and self.api_key.strip() and self.api_key != 'Your_API_Key':
            try:
                genai.configure(api_key=self.api_key)
                # Use flash model for faster responses
                model_names = ['gemini-1.5-flash-latest', 'gemini-1.5-flash', 'gemini-pro']
                for model_name in model_names:
                    try:
                        self.model = genai.GenerativeModel(model_name)
                        print(f"Maps Alternatives Service initialized with {model_name}")
                        break
                    except:
                        continue
            except Exception as e:
                print(f"Warning: Could not initialize Gemini for maps alternatives: {e}")
    
    def find_cheaper_alternatives(self, top_merchants: List[Dict[str, Any]], city: str) -> List[Dict[str, Any]]:
        """Find cheaper alternatives for top spending locations"""
        if not self.model or not top_merchants:
            return []
        
        alternatives = []
        
        # Focus on top 3 merchants with highest spending
        for merchant_data in top_merchants[:3]:
            merchant_name = merchant_data.get('name', '')
            category = merchant_data.get('category', '')
            total_spent = merchant_data.get('total', 0)
            
            # Skip if spending is low
            if total_spent < 500:
                continue
            
            # Find alternatives using Gemini
            alternative = self._find_alternative_for_merchant(merchant_name, category, city, total_spent)
            if alternative:
                alternatives.append(alternative)
        
        return alternatives
    
    def _find_alternative_for_merchant(self, merchant_name: str, category: str, city: str, amount: float) -> Dict[str, Any]:
        """Find cheaper alternative for a specific merchant"""
        try:
            prompt = f"""أنت خبير في التوفير والبحث عن بدائل أرخص في السعودية.

المستخدم ينفق {amount:.0f} ريال في {merchant_name} ({category}) في مدينة {city}.

ابحث عن بدائل أرخص في نفس المدينة. قدم:
1. اسم المكان البديل (يجب أن يكون حقيقي وموجود في {city})
2. السعر التقريبي (كم يمكن توفيره)
3. الموقع التقريبي في المدينة
4. لماذا هو أرخص

أرجع البيانات بتنسيق JSON فقط:
{{
  "alternative_name": "اسم المكان البديل",
  "estimated_savings": "المبلغ المتوقع توفيره شهرياً",
  "location": "الموقع في المدينة",
  "reason": "سبب كونه أرخص",
  "savings_percentage": "نسبة التوفير المئوية"
}}

كن واقعياً ومحدداً. استخدم أماكن حقيقية معروفة."""

            response = self.model.generate_content(prompt)
            text = response.text
            
            # Parse JSON response
            import json
            import re
            
            json_match = re.search(r'\{[^}]+\}', text, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                    return {
                        'original_merchant': merchant_name,
                        'original_category': category,
                        'original_spending': round(amount, 2),
                        'alternative_name': data.get('alternative_name', ''),
                        'estimated_savings': data.get('estimated_savings', ''),
                        'location': data.get('location', ''),
                        'reason': data.get('reason', ''),
                        'savings_percentage': data.get('savings_percentage', '')
                    }
                except:
                    pass
            
            return None
            
        except Exception as e:
            print(f"Error finding alternative for {merchant_name}: {e}")
            return None
    
    def get_alternatives_summary(self, alternatives: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get summary of all alternatives"""
        if not alternatives:
            return {
                'total_alternatives': 0,
                'total_potential_savings': 0,
                'recommendations': []
            }
        
        recommendations = []
        for alt in alternatives:
            recommendations.append(
                f"بدلاً من {alt['original_merchant']}, جرب {alt['alternative_name']} "
                f"({alt['location']}) - يمكنك توفير {alt['estimated_savings']}"
            )
        
        return {
            'total_alternatives': len(alternatives),
            'alternatives': alternatives,
            'recommendations': recommendations
        }
