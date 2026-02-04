"""
City Cost Service
Fetches live/near-live cost-of-living estimates using Gemini API
Caches results for 7 days to avoid API costs
Only uses anonymized data - never sends private user info
"""
import google.generativeai as genai
import os
from typing import Dict, Optional, Any
from dotenv import load_dotenv
from database import Database

load_dotenv()

class CityCostService:
    def __init__(self):
        """Initialize City Cost Service"""
        self.api_key = os.getenv('GEMINI_API_KEY')
        self.db = Database()
        self.model = None
        
        if self.api_key and self.api_key.strip() and self.api_key != 'Your_API_Key':
            try:
                genai.configure(api_key=self.api_key)
                
                # Try to get available models
                try:
                    available_models = [model.name for model in genai.list_models()]
                    print(f"City Cost Service - Available models: {available_models}")
                    
                    # Try models in order of preference
                    model_names = [
                        'models/gemini-1.5-flash-latest',
                        'models/gemini-1.5-flash',
                        'models/gemini-1.5-pro-latest',
                        'models/gemini-pro'
                    ]
                    
                    for model_name in model_names:
                        if model_name in available_models:
                            try:
                                model_id = model_name.replace('models/', '')
                                self.model = genai.GenerativeModel(model_id)
                                print(f"City Cost Service initialized with model: {model_name}")
                                break
                            except Exception as e:
                                print(f"Failed to initialize {model_name}: {e}")
                                continue
                except Exception as e:
                    print(f"Error listing models for city costs: {e}")
                    # Fallback to direct initialization
                    fallback_models = ['gemini-1.5-flash-latest', 'gemini-1.5-flash', 'gemini-pro']
                    for fallback_model in fallback_models:
                        try:
                            self.model = genai.GenerativeModel(fallback_model)
                            print(f"City Cost Service using fallback model: {fallback_model}")
                            break
                        except Exception as fallback_error:
                            print(f"Fallback model {fallback_model} failed: {fallback_error}")
                            continue
                
                if self.model:
                    print("City Cost Service initialized successfully with Gemini API")
                else:
                    print("Warning: Could not initialize any Gemini model for city costs")
                    
            except Exception as e:
                print(f"Warning: Could not initialize Gemini for city costs: {e}")
                self.model = None
        else:
            print("Warning: GEMINI_API_KEY not set. City cost service will use defaults.")
    
    def get_city_multiplier(self, city_name: str) -> float:
        """
        Get cost-of-living multiplier for a city relative to Dammam (1.0)
        Checks cache first, then fetches from Gemini if needed
        """
        # Check cache first
        cached = self.db.get_cached_city_costs(city_name)
        if cached:
            return cached['multiplier']
        
        # Fetch from Gemini API
        if self.model:
            try:
                cost_data = self._fetch_city_costs_from_gemini(city_name)
                if cost_data:
                    multiplier = self._calculate_multiplier(cost_data)
                    # Cache for 7 days
                    self.db.cache_city_costs(city_name, cost_data, multiplier, days=7)
                    return multiplier
            except Exception as e:
                print(f"Error fetching city costs from Gemini: {e}")
        
        # Fallback to default
        return self._get_default_multiplier(city_name)
    
    def _fetch_city_costs_from_gemini(self, city_name: str) -> Optional[Dict[str, Any]]:
        """Fetch city cost data using Gemini API with Google Maps context"""
        if not self.model:
            return None
        
        try:
            prompt = f"""أنت خبير في تكاليف المعيشة في المملكة العربية السعودية.
قم بتقدير متوسط تكاليف المعيشة في مدينة {city_name} بالسعودية.

قدم تقديرات تقريبية بناءً على:
1. متوسط أسعار الإيجار (شقة 2-3 غرف في حي متوسط)
2. متوسط تكلفة وجبة في مطعم متوسط
3. متوسط تكلفة القهوة في مقهى
4. متوسط تكلفة البقالة الشهرية (لأسرة صغيرة)
5. متوسط تكلفة المواصلات الشهرية

أرجع البيانات بتنسيق JSON فقط:
{{
  "rent_monthly": "النطاق السعري للإيجار الشهري",
  "restaurant_meal": "متوسط تكلفة وجبة",
  "coffee": "متوسط تكلفة قهوة",
  "grocery_monthly": "متوسط تكلفة البقالة الشهرية",
  "transport_monthly": "متوسط تكلفة المواصلات"
}}

استخدم البيانات العامة المتاحة وليس بيانات شخصية. كن واقعياً وموثقاً."""

            response = self.model.generate_content(prompt)
            text = response.text
            
            # Extract JSON from response
            import json
            import re
            
            json_match = re.search(r'\{[^}]+\}', text, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                    # Convert to numeric values where possible
                    cost_data = {
                        'rent_range': data.get('rent_monthly', 'غير متاح'),
                        'restaurant_avg': self._extract_price(data.get('restaurant_meal', '0')),
                        'coffee_avg': self._extract_price(data.get('coffee', '0')),
                        'grocery_monthly': self._extract_price(data.get('grocery_monthly', '0')),
                        'transport_monthly': self._extract_price(data.get('transport_monthly', '0'))
                    }
                    return cost_data
                except:
                    pass
            
            # Fallback parsing
            return self._parse_text_response(text)
            
        except Exception as e:
            print(f"Error fetching from Gemini: {e}")
            return None
    
    def _extract_price(self, text: str) -> float:
        """Extract numeric price from text"""
        import re
        # Find numbers in text
        numbers = re.findall(r'\d+(?:\.\d+)?', str(text))
        if numbers:
            return float(numbers[0])
        return 0.0
    
    def _parse_text_response(self, text: str) -> Dict[str, Any]:
        """Parse text response when JSON parsing fails"""
        return {
            'rent_range': 'غير متاح',
            'restaurant_avg': 0.0,
            'coffee_avg': 0.0,
            'grocery_monthly': 0.0,
            'transport_monthly': 0.0
        }
    
    def _calculate_multiplier(self, cost_data: Dict[str, Any]) -> float:
        """Calculate cost multiplier relative to Dammam (baseline = 1.0)"""
        # Use restaurant and grocery averages for calculation
        restaurant = cost_data.get('restaurant_avg', 0) or 50  # Default 50 SAR
        grocery = cost_data.get('grocery_monthly', 0) or 2000  # Default 2000 SAR
        
        # Baseline Dammam values (approximate)
        dammam_restaurant = 50
        dammam_grocery = 2000
        
        # Calculate weighted average
        if restaurant > 0 and grocery > 0:
            multiplier = ((restaurant / dammam_restaurant) + (grocery / dammam_grocery)) / 2
            # Normalize to reasonable range (0.7 to 1.5)
            return max(0.7, min(1.5, multiplier))
        
        return 1.0
    
    def _get_default_multiplier(self, city_name: str) -> float:
        """Fallback multiplier if API fails"""
        return 1.0
    
    def get_city_cost_details(self, city_name: str) -> Dict[str, Any]:
        """Get detailed city cost information"""
        # Check cache
        cached = self.db.get_cached_city_costs(city_name)
        if cached:
            return cached['cost_data']
        
        # Fetch if needed
        if self.model:
            cost_data = self._fetch_city_costs_from_gemini(city_name)
            if cost_data:
                multiplier = self._calculate_multiplier(cost_data)
                self.db.cache_city_costs(city_name, cost_data, multiplier, days=7)
                return cost_data
        
        # Return default structure
        # Return empty structure to indicate failure instead of fake data
        return {
            'rent_range': 'غير متاح',
            'restaurant_avg': 0.0,
            'coffee_avg': 0.0,
            'grocery_monthly': 0.0,
            'transport_monthly': 0.0,
            'is_real_data': False
        }

