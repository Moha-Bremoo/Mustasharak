"""
Maps Analysis Service
Uses Gemini API with Google Maps context to find cheaper alternatives
Never sends private user data - only category + city + anonymized spending
"""
import google.generativeai as genai
import os
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

load_dotenv()

class MapsAnalysisService:
    def __init__(self):
        """Initialize Maps Analysis Service"""
        self.api_key = os.getenv('GEMINI_API_KEY')
        self.model = None
        
        if self.api_key and self.api_key.strip() and self.api_key != 'Your_API_Key':
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                print("Maps Analysis Service initialized")
            except Exception as e:
                print(f"Warning: Could not initialize Gemini for maps analysis: {e}")
        else:
            print("Warning: GEMINI_API_KEY not set. Maps analysis unavailable.")
    
    def find_cheaper_alternatives(self, category: str, city: str, 
                                  average_spending: float) -> List[Dict[str, Any]]:
        """
        Find cheaper alternatives for a category in a city
        Only uses anonymized data: category, city, average spending amount
        
        Args:
            category: Expense category (Food, Transport, Shopping, etc.)
            city: City name (e.g., "Riyadh")
            average_spending: Average spending amount (anonymized)
            
        Returns:
            List of 3 alternatives with distance and estimated savings
        """
        if not self.model:
            return self._get_default_alternatives(category, city)
        
        try:
            prompt = self._create_maps_prompt(category, city, average_spending)
            response = self.model.generate_content(prompt)
            
            alternatives = self._parse_alternatives(response.text, category, city)
            return alternatives[:3]  # Return top 3
            
        except Exception as e:
            print(f"Error finding alternatives: {e}")
            return self._get_default_alternatives(category, city)
    
    def _create_maps_prompt(self, category: str, city: str, avg_spending: float) -> str:
        """Create prompt for Gemini with Google Maps context"""
        
        category_prompts = {
            'Food': f'مطاعم رخيصة في {city}',
            'Transport': f'خيارات مواصلات أرخص في {city}',
            'Shopping': f'متاجر ومولات بتسعير أفضل في {city}',
            'Entertainment': f'أماكن ترفيه بأسعار معقولة في {city}',
            'Utilities': f'خدمات مرافق بأسعار مناسبة في {city}'
        }
        
        search_term = category_prompts.get(category, f'خيارات أرخص في {city}')
        
        prompt = f"""أنت مساعد ذكي يستخدم معلومات من Google Maps.
قم بالبحث عن بدائل أرخص في مدينة {city} للمنطقة التالية:
- الفئة: {category}
- متوسط الإنفاق الحالي: {avg_spending:.2f} ريال

قم بإيجاد 3 بدائل أرخص وتقدير:
1. اسم المكان/الخدمة
2. الموقع التقريبي (الحي/المنطقة)
3. المسافة المتوقعة من وسط المدينة
4. التوفير المتوقع (بالنسبة المئوية أو المبلغ)
5. تقدير السعر الجديد

أرجع النتيجة بتنسيق JSON فقط:
{{
  "alternatives": [
    {{
      "name": "اسم المكان",
      "location": "الموقع",
      "estimated_distance_km": 5.2,
      "estimated_savings_percent": 20,
      "estimated_new_price": 40.0,
      "description": "وصف مختصر"
    }}
  ]
}}

استخدم معلومات عامة من Google Maps. لا تستخدم أي بيانات شخصية."""
        
        return prompt
    
    def _parse_alternatives(self, response_text: str, category: str, city: str) -> List[Dict[str, Any]]:
        """Parse alternatives from Gemini response"""
        import json
        import re
        
        try:
            # Extract JSON
            json_match = re.search(r'\{[^}]+\}', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                alternatives = data.get('alternatives', [])
                
                result = []
                for alt in alternatives:
                    result.append({
                        'name': alt.get('name', 'بديل غير محدد'),
                        'location': alt.get('location', city),
                        'distance_km': float(alt.get('estimated_distance_km', 0)),
                        'savings_percent': float(alt.get('estimated_savings_percent', 0)),
                        'estimated_new_price': float(alt.get('estimated_new_price', 0)),
                        'description': alt.get('description', ''),
                        'category': category
                    })
                
                return result
        except Exception as e:
            print(f"Error parsing alternatives: {e}")
        
        return self._get_default_alternatives(category, city)
    
    def _get_default_alternatives(self, category: str, city: str) -> List[Dict[str, Any]]:
        """Return empty list if API fails instead of fake data"""
        return []
    
    def analyze_rent_alternatives(self, city: str, current_rent: float) -> List[Dict[str, Any]]:
        """Find cheaper rent alternatives in the city"""
        if not self.model:
            return []
        
        try:
            prompt = f"""استخدم معلومات من Google Maps لإيجاد مناطق سكنية أرخص في {city}.
الإيجار الحالي: {current_rent:.2f} ريال شهرياً.

ابحث عن 3 مناطق/أحياء بديلة أرخص مع:
1. اسم المنطقة/الحي
2. المسافة المتوقعة من وسط المدينة
3. متوسط الإيجار المتوقع
4. نسبة التوفير

أرجع JSON:
{{
  "alternatives": [
    {{
      "area_name": "اسم المنطقة",
      "distance_km": 5.0,
      "estimated_rent": 3000.0,
      "savings_percent": 15.0
    }}
  ]
}}"""
            
            response = self.model.generate_content(prompt)
            return self._parse_rent_alternatives(response.text, city)
            
        except Exception as e:
            print(f"Error analyzing rent alternatives: {e}")
            return []
    
    def _parse_rent_alternatives(self, response_text: str, city: str) -> List[Dict[str, Any]]:
        """Parse rent alternatives"""
        import json
        import re
        
        try:
            json_match = re.search(r'\{[^}]+\}', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                alternatives = data.get('alternatives', [])
                return [
                    {
                        'area_name': alt.get('area_name', 'منطقة غير محدد'),
                        'distance_km': float(alt.get('distance_km', 0)),
                        'estimated_rent': float(alt.get('estimated_rent', 0)),
                        'savings_percent': float(alt.get('savings_percent', 0))
                    }
                    for alt in alternatives
                ]
        except:
            pass
        
        return []

