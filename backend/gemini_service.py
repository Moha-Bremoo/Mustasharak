import google.generativeai as genai
import json
import os
from typing import Dict, List, Any
from dotenv import load_dotenv

# Load environment variables
try:
    load_dotenv()
except Exception as e:
    print(f"Warning: Could not load .env file: {e}")

class GeminiService:
    def __init__(self):
        """Initialize Gemini API service"""
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key or self.api_key.strip() == '' or self.api_key == 'Your_API_Key':
            raise ValueError("GEMINI_API_KEY environment variable is required and must be set")
        
        genai.configure(api_key=self.api_key)
        self.model = None
        
        # Try to list available models first to see what's available
        try:
            available_models = [model.name for model in genai.list_models()]
            print(f"Available Gemini models: {available_models}")
            
            # Try models in order of preference
            model_names = [
                'models/gemini-1.5-flash',
                'models/gemini-1.5-pro',
                'models/gemini-pro',
                'gemini-1.5-flash',
                'gemini-1.5-pro',
                'gemini-pro'
            ]
            
            for model_name in model_names:
                # Check if model is in available models list
                if any(model_name in model or model.endswith(model_name.split('/')[-1]) for model in available_models):
                    try:
                        self.model = genai.GenerativeModel(model_name.split('/')[-1])
                        print(f"Successfully initialized model: {model_name}")
                        break
                    except Exception as e:
                        print(f"Failed to initialize {model_name}: {e}")
                        continue
        except Exception as e:
            print(f"Error listing models: {e}")
            # Fallback: try direct initialization
            try:
                self.model = genai.GenerativeModel('gemini-pro')
                print("Using fallback model: gemini-pro")
            except Exception as fallback_error:
                print(f"Fallback model also failed: {fallback_error}")
                raise ValueError(f"Could not initialize any Gemini model. Please check your API key. Error: {fallback_error}")
        
        if self.model is None:
            raise ValueError("No available Gemini models found. Please check your API key and model availability.")
    
    def analyze_expenses(self, expenses: List[Dict[str, Any]], financial_goal: str, city: str) -> Dict[str, Any]:
        """Analyze expenses and provide financial insights using Gemini AI"""
        try:
            # Prepare expense summary for AI analysis
            expense_summary = self._prepare_expense_summary(expenses)
            
            # Create the prompt for Gemini
            prompt = self._create_analysis_prompt(expense_summary, financial_goal, city)
            
            # Get AI response
            response = self.model.generate_content(prompt)
            
            # Parse the response
            analysis_result = self._parse_ai_response(response.text)
            
            return analysis_result
            
        except Exception as e:
            print(f"Error in Gemini analysis: {e}")
            return self._get_fallback_analysis(expenses, financial_goal)
    
    def _prepare_expense_summary(self, expenses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Prepare expense data summary for AI analysis"""
        if not expenses:
            return {"total_expenses": 0, "categories": {}, "monthly_average": 0}
        
        # Calculate totals by category
        category_totals = {}
        total_amount = 0
        
        for expense in expenses:
            category = expense.get('category', 'Other')
            amount = expense.get('amount', 0)
            
            if category not in category_totals:
                category_totals[category] = 0
            category_totals[category] += amount
            total_amount += amount
        
        # Calculate monthly average (assuming expenses are from recent months)
        monthly_average = total_amount / max(1, len(set(exp.get('date', '')[:7] for exp in expenses)))
        
        return {
            "total_expenses": total_amount,
            "monthly_average": monthly_average,
            "categories": category_totals,
            "expense_count": len(expenses),
            "date_range": self._get_date_range(expenses)
        }
    
    def _get_date_range(self, expenses: List[Dict[str, Any]]) -> Dict[str, str]:
        """Get the date range of expenses"""
        if not expenses:
            return {"start": "", "end": ""}
        
        dates = [exp.get('date', '') for exp in expenses if exp.get('date')]
        if not dates:
            return {"start": "", "end": ""}
        
        dates.sort()
        return {"start": dates[0], "end": dates[-1]}
    
    def _create_analysis_prompt(self, expense_summary: Dict[str, Any], financial_goal: str, city: str) -> str:
        """Create the prompt for Gemini AI analysis"""
        prompt = f"""
أنت مستشار مالي خبير متخصص في المملكة العربية السعودية. 
قم بتحليل البيانات المالية التالية وقدم توصيات مالية ذكية باللغة العربية.

البيانات المالية:
- إجمالي المصاريف: {expense_summary['total_expenses']:.2f} ريال سعودي
- متوسط المصاريف الشهرية: {expense_summary['monthly_average']:.2f} ريال سعودي
- عدد المعاملات: {expense_summary['expense_count']}
- فترة البيانات: من {expense_summary['date_range']['start']} إلى {expense_summary['date_range']['end']}

توزيع المصاريف حسب الفئة:
{json.dumps(expense_summary['categories'], ensure_ascii=False, indent=2)}

الهدف المالي: {financial_goal}
المدينة: {city}

يرجى تحليل البيانات وتقديم التوصيات التالية في تنسيق JSON:

{{
  "spending_analysis": {{
    "essential_ratio": "نسبة المصاريف الأساسية",
    "non_essential_ratio": "نسبة المصاريف غير الأساسية",
    "top_spending_category": "أكثر فئة صرف",
    "monthly_pattern": "نمط الصرف الشهري"
  }},
  "savings_recommendation": {{
    "recommended_monthly_savings": "المبلغ المقترح للادخار شهرياً",
    "estimated_months_to_goal": "عدد الأشهر المقدرة لتحقيق الهدف",
    "savings_percentage": "نسبة الادخار المقترحة من الدخل"
  }},
  "financial_insights": [
    "توصية مالية 1",
    "توصية مالية 2",
    "توصية مالية 3"
  ],
  "action_plan": [
    "خطوة عملية 1",
    "خطوة عملية 2",
    "خطوة عملية 3"
  ],
  "risk_assessment": "تقييم المخاطر المالية",
  "optimization_tips": [
    "نصيحة تحسين 1",
    "نصيحة تحسين 2"
  ]
}}

تأكد من أن جميع النصوص باللغة العربية وأن الأرقام واقعية ومناسبة للسوق السعودي.
"""
        return prompt
    
    def _parse_ai_response(self, response_text: str) -> Dict[str, Any]:
        """Parse the AI response and extract structured data"""
        try:
            # Try to extract JSON from the response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start != -1 and json_end != -1:
                json_str = response_text[json_start:json_end]
                return json.loads(json_str)
            else:
                # Fallback if no JSON found
                return self._parse_text_response(response_text)
                
        except json.JSONDecodeError as e:
            print(f"Error parsing AI response JSON: {e}")
            return self._parse_text_response(response_text)
        except Exception as e:
            print(f"Error parsing AI response: {e}")
            return self._get_default_response()
    
    def _parse_text_response(self, response_text: str) -> Dict[str, Any]:
        """Parse text response when JSON parsing fails"""
        return {
            "spending_analysis": {
                "essential_ratio": "تحليل المصاريف الأساسية",
                "non_essential_ratio": "تحليل المصاريف الثانوية",
                "top_spending_category": "أكثر فئة صرف",
                "monthly_pattern": "نمط الصرف الشهري"
            },
            "savings_recommendation": {
                "recommended_monthly_savings": "يُنصح بالادخار الشهري",
                "estimated_months_to_goal": "المدة المقدرة لتحقيق الهدف",
                "savings_percentage": "نسبة الادخار المقترحة"
            },
            "financial_insights": [
                "توصية مالية بناءً على تحليل البيانات",
                "نصيحة لتحسين الوضع المالي",
                "استراتيجية ادخار فعالة"
            ],
            "action_plan": [
                "وضع ميزانية شهرية محددة",
                "تتبع المصاريف بانتظام",
                "تحديد أولويات الإنفاق"
            ],
            "risk_assessment": "تقييم المخاطر المالية الحالية",
            "optimization_tips": [
                "تقليل المصاريف غير الضرورية",
                "استخدام عروض التسوق الذكية"
            ],
            "raw_response": response_text
        }
    
    def _get_fallback_analysis(self, expenses: List[Dict[str, Any]], financial_goal: str) -> Dict[str, Any]:
        """Provide fallback analysis when AI service fails"""
        total_expenses = sum(exp.get('amount', 0) for exp in expenses)
        monthly_average = total_expenses / max(1, len(expenses))
        
        return {
            "spending_analysis": {
                "essential_ratio": "70%",
                "non_essential_ratio": "30%",
                "top_spending_category": "الطعام",
                "monthly_pattern": f"متوسط شهري: {monthly_average:.2f} ريال"
            },
            "savings_recommendation": {
                "recommended_monthly_savings": f"{monthly_average * 0.2:.2f} ريال",
                "estimated_months_to_goal": "12 شهر",
                "savings_percentage": "20%"
            },
            "financial_insights": [
                "يُنصح بتتبع المصاريف بانتظام",
                "وضع ميزانية شهرية محددة",
                "تحديد أولويات الإنفاق"
            ],
            "action_plan": [
                "تسجيل جميع المصاريف يومياً",
                "مراجعة الميزانية أسبوعياً",
                "تحديد أهداف ادخار قصيرة وطويلة المدى"
            ],
            "risk_assessment": "مخاطر مالية متوسطة",
            "optimization_tips": [
                "تقليل المصاريف غير الضرورية",
                "البحث عن عروض أفضل للخدمات الأساسية"
            ]
        }
    
    def _get_default_response(self) -> Dict[str, Any]:
        """Get default response structure"""
        return {
            "spending_analysis": {
                "essential_ratio": "غير محدد",
                "non_essential_ratio": "غير محدد",
                "top_spending_category": "غير محدد",
                "monthly_pattern": "غير محدد"
            },
            "savings_recommendation": {
                "recommended_monthly_savings": "غير محدد",
                "estimated_months_to_goal": "غير محدد",
                "savings_percentage": "غير محدد"
            },
            "financial_insights": ["تحليل البيانات غير متاح حالياً"],
            "action_plan": ["يرجى المحاولة مرة أخرى"],
            "risk_assessment": "غير محدد",
            "optimization_tips": ["غير متاح حالياً"]
        }
