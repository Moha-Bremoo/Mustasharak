"""
Local LLM Service using Ollama
Supports multiple models: llama3.1, phi3, gemma2, qwen1.5
Default: phi3-mini (fastest)
Only accepts structured JSON data - never raw PDFs or user data
"""
import requests
import json
import os
from typing import Dict, List, Any, Optional
from typing_extensions import TypedDict

class LocalLLMService:
    def __init__(self, base_url: str = "http://localhost:11434", default_model: str = "mistral"):
        """
        Initialize Local LLM Service with Ollama
        
        Args:
            base_url: Ollama API base URL (default: http://localhost:11434)
            default_model: Default model to use (phi3-mini, llama3.1, gemma2, qwen2.5)
        """
        self.base_url = base_url.rstrip('/')
        self.default_model = default_model
        self.available_models = ["mistral", "phi3-mini", "llama3.1", "gemma2", "qwen2.5", "llava", "moondream"]
        
        # Check if Ollama is available
        self.available = self._check_ollama_availability()
        
        if not self.available:
            print("Warning: Ollama is not available. Local LLM features will be disabled.")
            print("To enable: Install Ollama from https://ollama.ai and ensure it's running")
        else:
            print(f"Local LLM service initialized with model: {self.default_model}")
    
    def _check_ollama_availability(self) -> bool:
        """Check if Ollama service is available"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except Exception:
            return False
    
    def analyze_expenses(self, expense_data: Dict[str, Any], financial_goal: str, 
                        city: str) -> Dict[str, Any]:
        """
        Analyze expense data using local LLM
        Only accepts structured JSON - never raw data
        
        Args:
            expense_data: Structured JSON with expenses (categories, totals, etc.)
            financial_goal: User's financial goal
            city: User's city
            
        Returns:
            Analysis results as dictionary
        """
        if not self.available:
            return self._get_fallback_analysis(expense_data)
        
        try:
            # Prepare anonymized data for analysis
            analysis_prompt = self._create_analysis_prompt(expense_data, financial_goal, city)
            
            # Call Ollama API
            response = self._call_ollama(analysis_prompt)
            
            # Parse response
            return self._parse_response(response, expense_data)
            
        except Exception as e:
            print(f"Error in local LLM analysis: {e}")
            return self._get_fallback_analysis(expense_data)
    
    def categorize_expenses(self, expenses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Categorize expenses using local LLM
        Only works with structured JSON data
        """
        if not self.available or len(expenses) == 0:
            return expenses
        
        try:
            # Create structured data for categorization
            expense_text = json.dumps(expenses, ensure_ascii=False)
            
            prompt = f"""أنت مساعد مالي ذكي. قم بتصنيف المصاريف التالية إلى فئات مناسبة.
المصاريف (JSON):
{expense_text}

قم بإرجاع نفس القائمة مع إضافة حقل 'category' مناسب لكل مصروف.
الفئات المتاحة: Food, Transport, Shopping, Entertainment, Utilities, Healthcare, Education, Other

أرجع JSON فقط بدون أي نص إضافي."""

            response = self._call_ollama(prompt)
            
            # Try to extract JSON from response
            try:
                json_start = response.find('[')
                json_end = response.rfind(']') + 1
                if json_start != -1:
                    categorized = json.loads(response[json_start:json_end])
                    return categorized if isinstance(categorized, list) and len(categorized) > 0 else expenses
            except:
                pass
            
            return expenses
            
        except Exception as e:
            print(f"Error categorizing expenses: {e}")
            return expenses
    
    def get_financial_reasoning(self, aggregated_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform financial reasoning on aggregated data using local LLM.
        Returns a structured JSON summary.
        """
        if not self.available:
            return self._get_fallback_reasoning()
        
        try:
            prompt = f"""You are a financial expert. Analyze the following aggregated financial data and provide a structured JSON summary.
Data:
{json.dumps(aggregated_data, ensure_ascii=False, indent=2)}

Return ONLY a JSON object with the following structure:
{{
  "user_profile": "A short descriptive profile (e.g., 'Conservative saver', 'High-risk spender')",
  "risk_level": "Low, Medium, or High",
  "financial_strengths": ["Strength 1", "Strength 2"],
  "financial_weaknesses": ["Weakness 1", "Weakness 2"]
}}
"""
            response = self._call_ollama(prompt)
            
            # Extract JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1:
                reasoning = json.loads(response[json_start:json_end])
                return reasoning
            
            return self._get_fallback_reasoning()
            
        except Exception as e:
            print(f"Error in local LLM reasoning: {e}")
            return self._get_fallback_reasoning()

    def _get_fallback_reasoning(self) -> Dict[str, Any]:
        """Fallback reasoning when LLM is unavailable or fails"""
        return {
            "user_profile": "Unknown (Analysis failed)",
            "risk_level": "Medium",
            "financial_strengths": ["Data processing completed"],
            "financial_weaknesses": ["Detailed AI reasoning unavailable"]
        }
    
    def _create_analysis_prompt(self, expense_data: Dict[str, Any], 
                                financial_goal: str, city: str) -> str:
        """Create analysis prompt for LLM"""
        total_expenses = expense_data.get('total_expenses', 0)
        monthly_avg = expense_data.get('monthly_average', 0)
        categories = expense_data.get('categories', {})
        
        prompt = f"""أنت مستشار مالي خبير. قم بتحليل البيانات المالية التالية باللغة العربية.

البيانات:
- إجمالي المصاريف: {total_expenses:.2f} ريال
- متوسط شهري: {monthly_avg:.2f} ريال
- الفئات: {json.dumps(categories, ensure_ascii=False)}

الهدف المالي: {financial_goal}
المدينة: {city}

قدم تحليلاً مختصراً يشمل:
1. ملخص الإنفاق
2. توصيات للادخار
3. نصائح لتحسين الوضع المالي

أرجع النتيجة بتنسيق JSON:
{{
  "summary": "ملخص الإنفاق",
  "savings_recommendations": ["توصية 1", "توصية 2"],
  "tips": ["نصيحة 1", "نصيحة 2"]
}}"""
        
        return prompt
    
    def _call_ollama(self, prompt: str, model: Optional[str] = None) -> str:
        """Call Ollama API"""
        if model is None:
            model = self.default_model
        
        try:
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9
                }
            }
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120  # Further increased timeout for complex reasoning or vision tasks
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '')
            else:
                print(f"Ollama API error: {response.status_code}")
                return ""
                
        except requests.exceptions.RequestException as e:
            print(f"Error calling Ollama: {e}")
            return ""
    
    def _parse_response(self, response: str, expense_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse LLM response"""
        try:
            # Try to extract JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                
                return {
                    "analysis": parsed,
                    "source": "local_llm",
                    "model": self.default_model
                }
        except Exception as e:
            print(f"Error parsing LLM response: {e}")
        
        # Fallback
        return self._get_fallback_analysis(expense_data)
    
    def _get_fallback_analysis(self, expense_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback analysis when LLM is unavailable"""
        total = expense_data.get('total_expenses', 0)
        monthly = expense_data.get('monthly_average', 0)
        
        return {
            "analysis": {
                "summary": f"إجمالي المصاريف: {total:.2f} ريال، متوسط شهري: {monthly:.2f} ريال",
                "savings_recommendations": [
                    "تتبع جميع المصاريف بانتظام",
                    "وضع ميزانية شهرية محددة"
                ],
                "tips": [
                    "قلل من المصاريف غير الضرورية",
                    "استفد من العروض والتخفيضات"
                ]
            },
            "source": "fallback",
            "model": None
        }
    
    def extract_text_from_image(self, image_data_base64: str) -> str:
        """
        Extract text from an image using a local vision model (e.g., LLaVA)
        """
        if not self.available:
            return ""
            
        # Try to find a vision model
        vision_models = ["llava", "moondream", "qwen2-vl"]
        available_vision = [m for m in self.get_available_models() if any(v in m for v in vision_models)]
        
        if not available_vision:
            print("No local vision models (LLaVA, etc.) found in Ollama.")
            return ""
            
        model = available_vision[0]
        
        try:
            payload = {
                "model": model,
                "prompt": "Extract all text from this bank statement image. Focus on dates, descriptions, and amounts.",
                "images": [image_data_base64],
                "stream": False
            }
            
            response = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=90)
            if response.status_code == 200:
                return response.json().get('response', '')
        except Exception as e:
            print(f"Error in local vision OCR: {e}")
            
        return ""

    def extract_expenses_from_image(self, image_data_base64: str) -> List[Dict[str, Any]]:
        """
        Extract structured expenses from an image using a local vision model
        """
        if not self.available:
            return []
            
        vision_models = ["llava", "moondream", "qwen2-vl"]
        available_vision = [m for m in self.get_available_models() if any(v in m for v in vision_models)]
        
        if not available_vision:
            return []
            
        model = available_vision[0]
        
        try:
            prompt = """Analyze this bank statement image and extract all transactions.
            Return ONLY a JSON list of objects with this format:
            [{"date": "YYYY-MM-DD", "description": "text", "amount": 123.45, "category": "text"}]
            If no transactions found, return []."""
            
            payload = {
                "model": model,
                "prompt": prompt,
                "images": [image_data_base64],
                "stream": False,
                "format": "json"
            }
            
            response = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=120)
            if response.status_code == 200:
                text = response.json().get('response', '')
                # Extract JSON from response
                json_start = text.find('[')
                json_end = text.rfind(']') + 1
                if json_start != -1:
                    return json.loads(text[json_start:json_end])
        except Exception as e:
            print(f"Error in local vision structured extraction: {e}")
            
        return []

    def get_available_models(self) -> List[str]:
        """Get list of available Ollama models"""
        if not self.available:
            return []
        
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            if response.status_code == 200:
                data = response.json()
                models = [model['name'].split(':')[0] for model in data.get('models', [])]
                # Filter to supported models
                available = [m for m in self.available_models if m in models]
                return available if available else self.available_models
        except:
            pass
        
        return self.available_models

