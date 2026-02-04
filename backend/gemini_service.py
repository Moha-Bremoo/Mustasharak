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
            
            # Try models in order of preference - use exact model names from API
            model_names = [
                'models/gemini-1.5-flash-latest',
                'models/gemini-1.5-flash',
                'models/gemini-1.5-pro-latest',
                'models/gemini-1.5-pro',
                'models/gemini-pro',
                'models/gemini-2.0-flash-exp'
            ]
            
            for model_name in model_names:
                # Check if model is in available models list
                if model_name in available_models:
                    try:
                        # Strip 'models/' prefix for GenerativeModel
                        model_id = model_name.replace('models/', '')
                        self.model = genai.GenerativeModel(model_id)
                        print(f"Successfully initialized model: {model_name}")
                        break
                    except Exception as e:
                        print(f"Failed to initialize {model_name}: {e}")
                        continue
        except Exception as e:
            print(f"Error listing models: {e}")
            # Fallback: try direct initialization with latest stable models
            fallback_models = ['gemini-1.5-flash-latest', 'gemini-1.5-flash', 'gemini-1.5-pro-latest', 'gemini-pro']
            for fallback_model in fallback_models:
                try:
                    self.model = genai.GenerativeModel(fallback_model)
                    print(f"Using fallback model: {fallback_model}")
                    break
                except Exception as fallback_error:
                    print(f"Fallback model {fallback_model} failed: {fallback_error}")
                    continue
        
        if self.model is None:
            raise ValueError("No available Gemini models found. Please check your API key and model availability.")
    
    def analyze_expenses(self, anonymized_metadata: Dict[str, Any], financial_goal: str, city: str) -> Dict[str, Any]:
        """
        Analyze expenses using Gemini AI
        ONLY accepts anonymized financial metadata - never raw bank data or private user info
        
        Args:
            anonymized_metadata: Dictionary with anonymized data:
                - total_expenses: float
                - monthly_average: float
                - category_totals: Dict[str, float]
                - expense_count: int
            financial_goal: User's financial goal (text)
            city: User's city (text)
        """
        try:
            # Ensure we only use anonymized metadata
            if not isinstance(anonymized_metadata, dict):
                raise ValueError("Only anonymized metadata dictionaries are accepted")
            
            # Validate that no private data is present
            private_keys = ['description', 'account', 'transaction_id', 'user_name', 'email', 'phone']
            for key in private_keys:
                if key in anonymized_metadata:
                    raise ValueError(f"Private data field '{key}' detected. Only anonymized metadata allowed.")
            
            # Create the prompt for Gemini with anonymized data only
            prompt = self._create_anonymized_prompt(anonymized_metadata, financial_goal, city)
            
            # Get AI response
            response = self.model.generate_content(prompt)
            
            # Parse the response
            analysis_result = self._parse_ai_response(response.text)
            
            return analysis_result
            
        except Exception as e:
            print(f"Error in Gemini analysis: {e}")
            return self._get_fallback_analysis_from_metadata(anonymized_metadata, financial_goal)
    
    def enhance_financial_advice(self, sanitized_data: Dict[str, Any], financial_goal: str, city: str) -> Dict[str, Any]:
        """
        Generate enhanced Arabic financial advice using Gemini.
        Input is already sanitized and aggregated by the local pipeline.
        """
        try:
            aggregated_info = sanitized_data.get('sanitized_aggregated_data', {})
            local_reasoning = sanitized_data.get('sanitized_reasoning', {})
            
            prompt = self._create_enhanced_prompt(aggregated_info, local_reasoning, financial_goal, city)
            
            response = self.model.generate_content(prompt)
            return self._parse_ai_response(response.text)
            
        except Exception as e:
            print(f"Error in Gemini enhancement: {e}")
            return self._get_default_response()

    def _create_enhanced_prompt(self, aggregated_info: Dict[str, Any], local_reasoning: Dict[str, Any], financial_goal: str, city: str) -> str:
        """Create a prompt that combines local reasoning with cloud intelligence"""
        
        prompt = f"""أنت مستشار مالي خبير في المملكة العربية السعودية. 
لقد قام نظامنا المحلي بتحليل البيانات المالية للمستخدم وخلص إلى النتائج التالية:

التحليل المحلي (Local Reasoning):
- ملف المستخدم: {local_reasoning.get('user_profile', 'غير محدد')}
- مستوى المخاطر: {local_reasoning.get('risk_level', 'متوسط')}
- نقاط القوة: {', '.join(local_reasoning.get('financial_strengths', []))}
- نقاط الضعف: {', '.join(local_reasoning.get('financial_weaknesses', []))}

البيانات المالية المجمعة (Aggregated Data):
- إجمالي المصاريف: {aggregated_info.get('total_expenses', 0)} ريال
- المتوسط الشهري: {aggregated_info.get('monthly_average', 0)} ريال
- توزيع الفئات: {json.dumps(aggregated_info.get('category_percentages', {}), ensure_ascii=False)}
- المصاريف الثابتة مقابل المتغيرة: {json.dumps(aggregated_info.get('fixed_vs_variable', {}), ensure_ascii=False)}

الهدف المالي: {financial_goal}
المدينة: {city}

بناءً على هذا التحليل المحلي، قم بتقديم نصائح مالية مفصلة وعملية باللغة العربية.
يجب أن تشمل الاستجابة:
1. شرح مفصل لملف المستخدم المالي (User Profile) بأسلوب مشجع.
2. خطة ادخار مخصصة للوصول إلى الهدف ({financial_goal}).
3. نصائح محددة لتقليل نقاط الضعف المذكورة.
4. اقتراحات ذكية بناءً على المدينة ({city}).

أرجع النتيجة بتنسيق JSON حصراً:
{{
  "high_level_insights": {{
    "spending_pattern": "وصف نمط الإنفاق",
    "financial_health": "تقييم الصحة المالية",
    "key_findings": ["نتيجة 1", "نتيجة 2"]
  }},
  "savings_plan_improvements": {{
    "recommended_monthly_savings": "المبلغ المقترح",
    "estimated_months_to_goal": "المدة المتوقعة",
    "optimization_strategies": ["استراتيجية 1", "استراتيجية 2"]
  }},
  "city_based_suggestions": ["اقتراح 1", "اقتراح 2"],
  "behavioral_recommendations": ["توصية 1", "توصية 2"]
}}
"""
        return prompt
    
    def _create_anonymized_prompt(self, metadata: Dict[str, Any], financial_goal: str, city: str) -> str:
        """Create prompt using only anonymized metadata"""
        total_expenses = metadata.get('total_expenses', 0)
        monthly_avg = metadata.get('monthly_average', 0)
        categories = metadata.get('category_totals', {})
        expense_count = metadata.get('expense_count', 0)
        
        prompt = f"""أنت مستشار مالي خبير متخصص في المملكة العربية السعودية. 
قم بتحليل البيانات المالية المجهولة التالية وقدم توصيات مالية ذكية باللغة العربية.

البيانات المالية المجهولة:
- إجمالي المصاريف: {total_expenses:.2f} ريال سعودي
- متوسط المصاريف الشهرية: {monthly_avg:.2f} ريال سعودي
- عدد المعاملات: {expense_count}

توزيع المصاريف حسب الفئة (مجهول):
{json.dumps(categories, ensure_ascii=False, indent=2)}

الهدف المالي: {financial_goal}
المدينة: {city}

قم بإنشاء:
1. رؤى عالية المستوى (High-level insights)
2. تحسينات خطة الادخار (Savings plan improvements)
3. اقتراحات مبنية على المدينة (City-based suggestions)
4. توصيات سلوكية (Behavioral recommendations)

يرجى تحليل البيانات وتقديم التوصيات التالية في تنسيق JSON:

{{
  "high_level_insights": {{
    "spending_pattern": "نمط الإنفاق العام",
    "financial_health": "الصحة المالية العامة",
    "key_findings": ["نتيجة 1", "نتيجة 2"]
  }},
  "savings_plan_improvements": {{
    "recommended_monthly_savings": "المبلغ المقترح للادخار شهرياً",
    "estimated_months_to_goal": "عدد الأشهر المقدرة لتحقيق الهدف",
    "optimization_strategies": ["استراتيجية 1", "استراتيجية 2"]
  }},
  "city_based_suggestions": [
    "اقتراح مبنى على المدينة 1",
    "اقتراح مبنى على المدينة 2"
  ],
  "behavioral_recommendations": [
    "توصية سلوكية 1",
    "توصية سلوكية 2",
    "توصية سلوكية 3"
  ]
}}

تأكد من أن جميع النصوص باللغة العربية وأن الأرقام واقعية ومناسبة للسوق السعودي.
لا تستخدم أي معلومات شخصية أو تفاصيل خاصة."""
        
        return prompt
    
    def _get_date_range(self, expenses: List[Dict[str, Any]]) -> Dict[str, str]:
        """Get the date range of expenses"""
        if not expenses:
            return {"start": "", "end": ""}
        
        dates = [exp.get('date', '') for exp in expenses if exp.get('date')]
        if not dates:
            return {"start": "", "end": ""}
        
        dates.sort()
        return {"start": dates[0], "end": dates[-1]}
    
    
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
    
    def _get_fallback_analysis_from_metadata(self, metadata: Dict[str, Any], financial_goal: str) -> Dict[str, Any]:
        """Provide fallback analysis when AI service fails - using anonymized metadata only"""
        total_expenses = metadata.get('total_expenses', 0)
        monthly_average = metadata.get('monthly_average', 0)
        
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
    def extract_expenses_from_image(self, image_data: bytes) -> List[Dict[str, Any]]:
        """
        Extract expenses directly as JSON from an image using Gemini Vision.
        """
        try:
            # Use the initialized model or fallback to 1.5-flash
            vision_model = self.model if self.model else genai.GenerativeModel('gemini-1.5-flash')
            
            prompt = """
        قم بتحليل صورة كشف الحساب البنكي هذه واستخرج جميع المعاملات المالية.
        
        **مهم جداً**: استخرج اسم المتجر/المكان والتفاصيل الكاملة لكل معاملة.
        
        أرجع النتيجة بتنسيق JSON كقائمة:
        [
          {
            "date": "YYYY-MM-DD",
            "description": "الوصف الكامل مع اسم المتجر/المكان (مثال: POS purchase - Starbucks, Online purchase - Carrefour)",
            "amount": 123.45
          }
        ]
        
        **تعليمات**:
        - استخرج اسم المتجر أو المكان من العمود Transaction Details
        - اذكر نوع المعاملة (POS purchase, Online purchase, Transfer, إلخ)
        - المبلغ من عمود Debit
        - التاريخ من عمود Date
        - لا تضف حقل category (سيتم تصنيفها تلقائياً)
        
        إذا لم تجد معاملات، أرجع [].
        """
            
            response = vision_model.generate_content([
                prompt,
                {'mime_type': 'image/png', 'data': image_data}
            ])
            
            # Parse JSON from response
            text = response.text
            json_start = text.find('[')
            json_end = text.rfind(']') + 1
            
            if json_start != -1 and json_end != -1:
                expenses = json.loads(text[json_start:json_end])
                # Ensure all expenses have category field (will be categorized later)
                for exp in expenses:
                    if 'category' not in exp:
                        exp['category'] = 'Other'
                return expenses
            return []
        except Exception as e:
            print(f"Error in Gemini Vision expense extraction: {e}")
            return []

    def extract_text_from_image(self, image_data: bytes) -> str:
        """
        Extract text from an image using Gemini Vision (Gemini 1.5 Flash)
        Useful for OCR of scanned bank statements.
        """
        try:
            # Use the initialized model or fallback to 1.5-flash
            vision_model = self.model if self.model else genai.GenerativeModel('gemini-1.5-flash')
            
            prompt = """
            قم باستخراج جميع النصوص من صورة كشف الحساب البنكي هذه. 
            ركز بشكل خاص على المعاملات (التاريخ، الوصف، المبلغ).
            أرجع النص المستخرج فقط كما هو موجود في الصورة.
            """
            
            response = vision_model.generate_content([
                prompt,
                {'mime_type': 'image/png', 'data': image_data}
            ])
            
            return response.text
        except Exception as e:
            print(f"Error in Gemini Vision extraction: {e}")
            return ""
