"""
Investment Advisor Service
Provides investment recommendations based on savings and risk profile
"""
import os
from typing import Dict, Any, List
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

class InvestmentAdvisor:
    def __init__(self):
        """Initialize Investment Advisor with Gemini API"""
        self.api_key = os.getenv('GEMINI_API_KEY')
        self.model = None
        
        if self.api_key and self.api_key.strip() and self.api_key != 'Your_API_Key':
            try:
                genai.configure(api_key=self.api_key)
                model_names = ['gemini-1.5-flash-latest', 'gemini-1.5-flash', 'gemini-pro']
                for model_name in model_names:
                    try:
                        self.model = genai.GenerativeModel(model_name)
                        print(f"Investment Advisor initialized with {model_name}")
                        break
                    except:
                        continue
            except Exception as e:
                print(f"Warning: Could not initialize Gemini for investment advisor: {e}")
    
    def get_investment_recommendations(self, monthly_savings: float, user_profile: Dict[str, Any], 
                                      city: str) -> Dict[str, Any]:
        """Get personalized investment recommendations"""
        if not self.model or monthly_savings < 100:
            return self._get_default_recommendations(monthly_savings)
        
        # Determine risk profile
        age = user_profile.get('age', 30)
        has_children = user_profile.get('has_children', False)
        is_married = user_profile.get('is_married', False)
        
        risk_profile = self._determine_risk_profile(age, has_children, is_married, monthly_savings)
        
        # Get AI recommendations
        recommendations = self._get_ai_recommendations(monthly_savings, risk_profile, city)
        
        return {
            'monthly_savings': round(monthly_savings, 2),
            'risk_profile': risk_profile,
            'recommendations': recommendations
        }
    
    def _determine_risk_profile(self, age: int, has_children: bool, is_married: bool, 
                                monthly_savings: float) -> str:
        """Determine investment risk profile"""
        # Conservative if: older, has children, or low savings
        if age > 50 or has_children or monthly_savings < 500:
            return 'conservative'
        # Moderate if: middle-aged, married, moderate savings
        elif age > 35 or is_married or monthly_savings < 2000:
            return 'moderate'
        # Aggressive if: young, single, high savings
        else:
            return 'aggressive'
    
    def _get_ai_recommendations(self, monthly_savings: float, risk_profile: str, 
                               city: str) -> List[Dict[str, Any]]:
        """Get AI-powered investment recommendations"""
        try:
            prompt = f"""أنت مستشار استثماري متخصص في السوق السعودي.

المستخدم لديه {monthly_savings:.0f} ريال شهرياً للادخار/الاستثمار.
الملف الاستثماري: {risk_profile}
المدينة: {city}

قدم 3-4 توصيات استثمارية مناسبة للسوق السعودي:
1. حسابات التوفير/الودائع
2. الأسهم السعودية (تداول)
3. صناديق الاستثمار
4. العقارات (إن كان مناسباً)

لكل توصية، قدم:
- النوع
- المبلغ المقترح شهرياً
- العائد المتوقع
- مستوى المخاطرة
- نصيحة محددة

أرجع البيانات بتنسيق JSON كمصفوفة:
[
  {{
    "type": "نوع الاستثمار",
    "monthly_amount": "المبلغ الشهري المقترح",
    "expected_return": "العائد المتوقع سنوياً",
    "risk_level": "منخفض/متوسط/عالي",
    "advice": "نصيحة محددة"
  }}
]

كن واقعياً ومحافظاً في التقديرات."""

            response = self.model.generate_content(prompt)
            text = response.text
            
            # Parse JSON response
            import json
            import re
            
            json_match = re.search(r'\[[^\]]+\]', text, re.DOTALL)
            if json_match:
                try:
                    recommendations = json.loads(json_match.group())
                    return recommendations
                except:
                    pass
            
            return self._get_default_recommendations(monthly_savings)
            
        except Exception as e:
            print(f"Error getting AI investment recommendations: {e}")
            return self._get_default_recommendations(monthly_savings)
    
    def _get_default_recommendations(self, monthly_savings: float) -> List[Dict[str, Any]]:
        """Get default investment recommendations"""
        recommendations = []
        
        if monthly_savings >= 500:
            recommendations.append({
                'type': 'حساب توفير',
                'monthly_amount': f'{monthly_savings * 0.3:.0f} ريال',
                'expected_return': '2-3% سنوياً',
                'risk_level': 'منخفض',
                'advice': 'ابدأ بحساب توفير في بنك سعودي للأموال الطارئة'
            })
        
        if monthly_savings >= 1000:
            recommendations.append({
                'type': 'صناديق استثمار',
                'monthly_amount': f'{monthly_savings * 0.5:.0f} ريال',
                'expected_return': '5-8% سنوياً',
                'risk_level': 'متوسط',
                'advice': 'استثمر في صناديق متنوعة عبر تطبيقات مثل الراجحي أو الأهلي'
            })
        
        if monthly_savings >= 2000:
            recommendations.append({
                'type': 'أسهم سعودية',
                'monthly_amount': f'{monthly_savings * 0.2:.0f} ريال',
                'expected_return': '8-12% سنوياً',
                'risk_level': 'متوسط-عالي',
                'advice': 'ابدأ بأسهم شركات كبيرة مثل أرامكو، سابك، الراجحي'
            })
        
        return recommendations
