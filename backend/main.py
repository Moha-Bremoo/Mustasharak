from flask import Flask, request, jsonify, send_from_directory, session
from datetime import datetime
from flask_cors import CORS
import os
import tempfile
from werkzeug.utils import secure_filename
import json
from typing import Dict, List, Any
from functools import wraps

# Import our custom modules
from data_parser import DataParser
from gemini_service import GeminiService
from finance_logic import FinanceLogic
from city_costs import CityCosts
from database import Database
from local_llm_service import LocalLLMService
from city_cost_service import CityCostService
from maps_analysis import MapsAnalysisService
from forecast_service import ForecastService
from export_service import ExportService
from sanitization_service import SanitizationService
from subscription_service import SubscriptionService
from merchant_extractor import MerchantExtractor
from maps_alternatives_service import MapsAlternativesService
from investment_advisor import InvestmentAdvisor

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
CORS(app, supports_credentials=True)  # Enable CORS for frontend communication

# Initialize database
db = Database()

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
UPLOAD_FOLDER = tempfile.gettempdir()
ALLOWED_EXTENSIONS = {'pdf', 'csv', 'xlsx', 'xls'}

# Initialize services
city_costs = CityCosts()

# Initialize Local LLM Service (Ollama)
try:
    local_llm_service = LocalLLMService()
    LOCAL_LLM_AVAILABLE = local_llm_service.available
    print(f"Local LLM service available: {LOCAL_LLM_AVAILABLE}")
except Exception as e:
    print(f"Warning: Local LLM service not available: {e}")
    local_llm_service = None
    LOCAL_LLM_AVAILABLE = False

# Initialize Gemini service (will fail gracefully if API key not provided)
try:
    # Check if API key is set and valid
    api_key = os.getenv('GEMINI_API_KEY', '').strip()
    if api_key and api_key != 'Your_API_Key' and len(api_key) > 10:
        gemini_service = GeminiService()
        GEMINI_AVAILABLE = True
        print("Gemini service initialized successfully")
    else:
        print("Warning: GEMINI_API_KEY not set or invalid. AI features will be disabled.")
        print("To enable AI features, set GEMINI_API_KEY in your .env file")
        gemini_service = None
        GEMINI_AVAILABLE = False
except Exception as e:
    print(f"Warning: Gemini service not available: {e}")
    print("Please check:")
    print("1. GEMINI_API_KEY is set in .env file")
    print("2. API key is valid and has access to Gemini models")
    print("3. You have installed: pip install google-generativeai")
    gemini_service = None
    GEMINI_AVAILABLE = False

# Initialize DataParser with Gemini service for OCR fallback
data_parser = DataParser(gemini_service=gemini_service, local_llm_service=local_llm_service)

# Initialize other services
finance_logic = FinanceLogic()
city_cost_service = CityCostService()
maps_analysis_service = MapsAnalysisService()
forecast_service = ForecastService()
export_service = ExportService()
sanitization_service = SanitizationService()
subscription_service = SubscriptionService()
merchant_extractor = MerchantExtractor()
maps_alternatives_service = MapsAlternativesService()
investment_advisor = InvestmentAdvisor()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        session_token = request.headers.get('Authorization') or request.cookies.get('session_token')
        if not session_token:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        
        # Remove 'Bearer ' prefix if present
        if session_token.startswith('Bearer '):
            session_token = session_token[7:]
        
        user = db.validate_session(session_token)
        if not user:
            return jsonify({'success': False, 'error': 'Invalid or expired session'}), 401
        
        request.user = user
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Serve the main HTML page (login if not authenticated)"""
    return send_from_directory('../frontend', 'login.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('../frontend', filename)

@app.route('/api/cities', methods=['GET'])
def get_cities():
    """Get list of available Saudi cities"""
    try:
        cities = city_costs.get_available_cities()
        return jsonify({
            'success': True,
            'cities': cities
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting cities: {str(e)}'
        }), 500

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        full_name = data.get('full_name', '').strip()
        
        if not username or not email or not password:
            return jsonify({
                'success': False,
                'error': 'Username, email, and password are required'
            }), 400
        
        if len(password) < 6:
            return jsonify({
                'success': False,
                'error': 'Password must be at least 6 characters'
            }), 400
        
        user_id = db.create_user(username, email, password, full_name)
        if user_id:
            session_token = db.create_session(user_id)
            
            # Save profile data if provided during registration
            profile_data = {}
            if data.get('preferred_city'):
                profile_data['preferred_city'] = data.get('preferred_city')
            if data.get('marital_status'):
                profile_data['marital_status'] = data.get('marital_status')
            if data.get('employment_status'):
                profile_data['employment_status'] = data.get('employment_status')
            if data.get('family_members'):
                profile_data['family_members'] = int(data.get('family_members', 1))
            if 'has_financial_commitments' in data:
                profile_data['has_financial_commitments'] = data.get('has_financial_commitments', False)
            if data.get('main_goal'):
                profile_data['main_goal'] = data.get('main_goal')
            
            if profile_data:
                db.update_user_profile(user_id, **profile_data)
            
            return jsonify({
                'success': True,
                'message': 'User created successfully',
                'session_token': session_token,
                'user': {
                    'id': user_id,
                    'username': username,
                    'email': email,
                    'full_name': full_name
                }
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': 'Username or email already exists'
            }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error registering user: {str(e)}'
        }), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({
                'success': False,
                'error': 'Username and password are required'
            }), 400
        
        user = db.authenticate_user(username, password)
        if user:
            session_token = db.create_session(user['id'])
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'session_token': session_token,
                'user': user
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Invalid username or password'
            }), 401
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error logging in: {str(e)}'
        }), 500

@app.route('/api/auth/logout', methods=['POST'])
@require_auth
def logout():
    """Logout user"""
    try:
        session_token = request.headers.get('Authorization') or request.cookies.get('session_token')
        if session_token.startswith('Bearer '):
            session_token = session_token[7:]
        db.delete_session(session_token)
        return jsonify({
            'success': True,
            'message': 'Logged out successfully'
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error logging out: {str(e)}'
        }), 500

@app.route('/api/auth/me', methods=['GET'])
@require_auth
def get_current_user():
    """Get current user information"""
    return jsonify({
        'success': True,
        'user': request.user
    }), 200

@app.route('/api/analyze', methods=['POST'])
@require_auth
def analyze_expenses():
    """Main endpoint for expense analysis"""
    try:
        # Get form data
        financial_goal = request.form.get('financial_goal', '')
        goal_amount = float(request.form.get('goal_amount', 0))
        city = request.form.get('city', 'Riyadh')
        use_cloud_fallback = request.form.get('use_cloud_fallback', 'false').lower() == 'true'
        
        # Extract additional profile fields from form
        marital_status = request.form.get('marital_status')
        employment_status = request.form.get('employment_status')
        family_members = request.form.get('family_members')
        has_financial_commitments = request.form.get('has_financial_commitments', 'false').lower() == 'true'
        
        # Update user profile with these fields if provided
        if marital_status or employment_status or family_members:
            try:
                db.update_user_profile(
                    user_id=request.user['id'],
                    marital_status=marital_status,
                    employment_status=employment_status,
                    family_members=int(family_members) if family_members and family_members.isdigit() else None,
                    has_financial_commitments=has_financial_commitments,
                    preferred_city=city,
                    main_goal=financial_goal
                )
            except Exception as e:
                print(f"Warning: Could not update profile during analysis: {e}")
        
        # Get manual expenses if provided
        manual_expenses_text = request.form.get('manual_expenses', '')
        manual_expenses = []
        if manual_expenses_text:
            try:
                manual_expenses = json.loads(manual_expenses_text)
            except json.JSONDecodeError:
                manual_expenses = []
        
        # Process uploaded files
        all_expenses = []
        
        # Process main bank file
        if 'main_bank_file' in request.files:
            main_file = request.files['main_bank_file']
            if main_file and main_file.filename and allowed_file(main_file.filename):
                original_filename = main_file.filename  # Preserve original filename
                filename = secure_filename(main_file.filename)
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                main_file.save(file_path)
                
                # Extract file extension from ORIGINAL filename (before sanitization)
                if '.' in original_filename:
                    file_extension = original_filename.rsplit('.', 1)[1].lower()
                    print(f"Original filename: {original_filename}")
                    print(f"Sanitized filename: {filename}")
                    print(f"Detected file extension: {file_extension}")
                else:
                    print(f"WARNING: No extension in {original_filename}, defaulting to pdf")
                    file_extension = 'pdf'
                
                print(f"Calling parse_file with extension: {file_extension}")
                expenses = data_parser.parse_file(file_path, file_extension, use_cloud_fallback=True)
                all_expenses.extend(expenses)
                
                # Clean up temporary file
                os.remove(file_path)
        
        # Process secondary bank file (optional)
        if 'secondary_bank_file' in request.files:
            secondary_file = request.files['secondary_bank_file']
            if secondary_file and secondary_file.filename and allowed_file(secondary_file.filename):
                filename = secure_filename(secondary_file.filename)
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                secondary_file.save(file_path)
                
                # Safely extract file extension
                if '.' in filename:
                    file_extension = filename.rsplit('.', 1)[1].lower()
                else:
                    file_extension = 'csv'  # Default fallback
                expenses = data_parser.parse_file(file_path, file_extension, use_cloud_fallback)
                all_expenses.extend(expenses)
                
                # Clean up temporary file
                os.remove(file_path)
        
        # Add manual expenses
        if manual_expenses and isinstance(manual_expenses, list):
            all_expenses.extend(manual_expenses)
        
        # Validate we have expenses before processing
        if not all_expenses or len(all_expenses) == 0:
            return jsonify({
                'success': False,
                'error': 'لم يتم العثور على أي مصاريف في الملفات المرفوعة. يرجى التأكد من وضوح الملف أو إدخال المصاريف يدوياً.'
            }), 400
        
        print(f"\n{'='*60}")
        print(f"ANALYSIS STARTED")
        print(f"{'='*60}")
        print(f"Total expenses extracted: {len(all_expenses)}")
        print(f"Sample expenses (first 3): {all_expenses[:3]}")
        print(f"Financial goal: {financial_goal}")
        print(f"Goal amount: {goal_amount}")
        print(f"City: {city}")
        
        # 1. Parse (Already done above)
        
        # 2. Local Categorize (Private data stays local)
        print(f"\n{'='*60}")
        print(f"STEP 2: CATEGORIZATION")
        print(f"{'='*60}")
        try:
            if LOCAL_LLM_AVAILABLE and local_llm_service:
                try:
                    print("Using Local LLM for categorization...")
                    all_expenses = local_llm_service.categorize_expenses(all_expenses)
                except Exception as e:
                    print(f"Local LLM categorization failed, using rule-based: {e}")
                    all_expenses = data_parser.categorize_expenses(all_expenses)
            else:
                print("Using rule-based categorization...")
                print(f"Expenses before categorization: {len(all_expenses)}")
                if all_expenses:
                    print(f"Sample expense: {all_expenses[0]}")
                all_expenses = data_parser.categorize_expenses(all_expenses)
                print(f"Expenses after categorization: {len(all_expenses)}")
                if all_expenses:
                    print(f"Sample categorized expense: {all_expenses[0]}")
            
            # Log category distribution
            categories = {}
            for exp in all_expenses:
                cat = exp.get('category', 'Unknown')
                categories[cat] = categories.get(cat, 0) + 1
            print(f"Category distribution: {categories}")
        except Exception as e:
            print(f"Error categorizing expenses: {e}")
            return jsonify({'success': False, 'error': f'خطأ في تصنيف المصاريف: {str(e)}'}), 500

        # 3. Aggregate (Local Only)
        print(f"\n{'='*60}")
        print(f"STEP 3: AGGREGATION")
        print(f"{'='*60}")
        llm_input = finance_logic.get_llm_input_data(all_expenses, city)
        aggregated_data = llm_input.get('aggregated_data', {})
        print(f"Aggregated data: {aggregated_data}")
        
        # 4. Local Reason (Mistral-7B)
        print(f"\n{'='*60}")
        print(f"STEP 4: LOCAL REASONING")
        print(f"{'='*60}")
        local_reasoning = {}
        if LOCAL_LLM_AVAILABLE and local_llm_service:
            try:
                print("Getting local LLM financial reasoning...")
                local_reasoning = local_llm_service.get_financial_reasoning(aggregated_data)
                print(f"Local reasoning result: {local_reasoning}")
            except Exception as e:
                print(f"Local LLM reasoning failed: {e}")
        else:
            print("Local LLM not available, skipping local reasoning")
        
        # 5. Sanitize (Local Only)
        print(f"\n{'='*60}")
        print(f"STEP 5: SANITIZATION")
        print(f"{'='*60}")
        sanitized_payload = sanitization_service.sanitize_all(aggregated_data, local_reasoning)
        print(f"Sanitized payload ready for cloud")
        
        # 6. Cloud Enhance (Gemini)
        print(f"\n{'='*60}")
        print(f"STEP 6: CLOUD ENHANCEMENT (GEMINI)")
        print(f"{'='*60}")
        ai_analysis = {}
        if GEMINI_AVAILABLE and gemini_service:
            try:
                print("Calling Gemini API for enhanced financial advice...")
                # Use the new enhancement method
                gemini_analysis = gemini_service.enhance_financial_advice(
                    sanitized_payload, financial_goal, city
                )
                ai_analysis['gemini'] = gemini_analysis
                print(f"Gemini analysis received: {gemini_analysis}")
            except Exception as e:
                print(f"Gemini enhancement failed: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("Gemini not available, skipping cloud enhancement")
        
        # Add local reasoning to the final analysis for the UI
        ai_analysis['local_llm_reasoning'] = local_reasoning
        
        # 6.5 Detect Subscriptions
        print(f"\n{'='*60}")
        print(f"STEP 6.5: SUBSCRIPTION DETECTION")
        print(f"{'='*60}")
        subscriptions = subscription_service.detect_subscriptions(all_expenses)
        print(f"Detected {len(subscriptions)} subscriptions")
        
        # 6.6 Extract Merchant Information
        print(f"\n{'='*60}")
        print(f"STEP 6.6: MERCHANT ANALYSIS")
        print(f"{'='*60}")
        top_merchants = merchant_extractor.get_top_merchants(all_expenses, limit=5)
        merchant_insights = merchant_extractor.get_merchant_insights(all_expenses)
        print(f"Top merchants: {top_merchants}")
        print(f"Merchant insights: {merchant_insights}")
        
        # Get user profile for real income/status
        user_profile = db.get_user_profile(request.user['id'])
        
        # 7. Finalize (Calculate financial summary)
        print(f"\n{'='*60}")
        print(f"STEP 7: FINANCIAL SUMMARY CALCULATION")
        print(f"{'='*60}")
        financial_summary = finance_logic.calculate_financial_summary(
            all_expenses, financial_goal, goal_amount, city, ai_analysis, 
            user_profile=user_profile,
            subscriptions=subscriptions
        )
        
        # Add merchant insights to summary (frontend expects merchant_insights)
        financial_summary['merchant_insights'] = merchant_insights
        
        # Find cheaper alternatives for top spending locations
        print(f"\n{'='*60}")
        print(f"FINDING CHEAPER ALTERNATIVES")
        print(f"{'='*60}")
        cheaper_alternatives = maps_alternatives_service.find_cheaper_alternatives(top_merchants, city)
        alternatives_summary = maps_alternatives_service.get_alternatives_summary(cheaper_alternatives)
        print(f"Found {len(cheaper_alternatives)} cheaper alternatives")
        
        financial_summary['cheaper_alternatives'] = alternatives_summary
        
        # Get investment recommendations
        print(f"\n{'='*60}")
        print(f"GENERATING INVESTMENT RECOMMENDATIONS")
        print(f"{'='*60}")
        monthly_savings = financial_summary.get('savings_plan', {}).get('recommended_monthly_savings', 0)
        investment_recommendations = investment_advisor.get_investment_recommendations(
            monthly_savings, user_profile, city
        )
        # Handle both dict and list return types
        if isinstance(investment_recommendations, dict):
            rec_count = len(investment_recommendations.get('recommendations', []))
            # Extract the recommendations array for frontend
            investment_recommendations = investment_recommendations.get('recommendations', [])
        else:
            rec_count = len(investment_recommendations) if investment_recommendations else 0
            investment_recommendations = investment_recommendations or []
        print(f"Generated {rec_count} investment recommendations")
        
        financial_summary['investment_recommendations'] = investment_recommendations
        
        # Add profile impact analysis (temporarily disabled - method needs to be added to FinanceLogic class)
        # print(f"\n{'='*60}")
        # print(f"ANALYZING PROFILE IMPACT")
        # print(f"{'='*60}")
        # profile_impact = finance_logic.analyze_profile_impact(user_profile, financial_summary.get('basic_metrics', {}))
        # print(f"Profile impact analysis complete")
        # financial_summary['profile_impact'] = profile_impact
        
        # Calculate Privacy Score
        # 100% if local reasoning worked and no cloud fallback used for OCR
        # 70% if cloud fallback used for OCR but reasoning was local
        # 30% if cloud fallback used for reasoning
        privacy_score = 100
        if not LOCAL_LLM_AVAILABLE or not local_reasoning:
            privacy_score = 30
        elif use_cloud_fallback:
            # If they allowed cloud, we might have used it for OCR
            # We'll refine this once we update data_parser
            privacy_score = 70
            
        financial_summary['privacy_score'] = privacy_score
        
        # Add forecast (only if we have expenses)
        try:
            if all_expenses and len(all_expenses) > 0:
                forecast = forecast_service.forecast_expenses(all_expenses, months=3)
                financial_summary['forecast'] = forecast
            else:
                financial_summary['forecast'] = {
                    'method': 'none',
                    'forecast': {},
                    'total_forecasted': 0
                }
        except Exception as e:
            print(f"Forecast error: {e}")
            financial_summary['forecast'] = {
                'method': 'error',
                'forecast': {},
                'total_forecasted': 0
            }
        
        # Save analysis to database
        analysis_id = db.save_analysis(
            user_id=request.user['id'],
            financial_goal=financial_goal,
            goal_amount=goal_amount,
            city=city,
            expenses_data=all_expenses,
            financial_summary=financial_summary
        )
        
        # Prepare response
        response = {
            'success': True,
            'data': {
                'analysis_id': analysis_id,
                'expenses_count': len(all_expenses),
                'financial_summary': financial_summary,
                'privacy_score': privacy_score,
                'ai_available': GEMINI_AVAILABLE,
                'processed_files': {
                    'main_bank': 'main_bank_file' in request.files and request.files['main_bank_file'].filename,
                    'secondary_bank': 'secondary_bank_file' in request.files and request.files['secondary_bank_file'].filename,
                    'manual_expenses': len(manual_expenses) > 0
                }
            }
        }
        
        return jsonify(response)
        
    except ValueError as e:
        print(f"Value error in analyze_expenses: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'خطأ في القيم المدخلة: {str(e)}'
        }), 400
    except IndexError as e:
        print(f"Index error in analyze_expenses: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'خطأ في معالجة البيانات: لا توجد بيانات كافية للتحليل'
        }), 400
    except Exception as e:
        print(f"Error in analyze_expenses: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'خطأ في تحليل المصاريف: {str(e)}'
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'gemini_available': GEMINI_AVAILABLE,
        'local_llm_available': LOCAL_LLM_AVAILABLE,
        'services': {
            'data_parser': 'available',
            'finance_logic': 'available',
            'city_costs': 'available',
            'city_cost_service': 'available',
            'gemini_service': 'available' if GEMINI_AVAILABLE else 'unavailable',
            'local_llm_service': 'available' if LOCAL_LLM_AVAILABLE else 'unavailable',
            'maps_analysis': 'available' if GEMINI_AVAILABLE else 'unavailable',
            'forecast_service': 'available',
            'export_service': 'available'
        }
    })

@app.route('/api/analyses', methods=['GET'])
@require_auth
def get_analyses():
    """Get all analyses for current user"""
    try:
        limit = request.args.get('limit', 50, type=int)
        analyses = db.get_user_analyses(request.user['id'], limit)
        return jsonify({
            'success': True,
            'analyses': analyses
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting analyses: {str(e)}'
        }), 500

@app.route('/api/analyses/<int:analysis_id>', methods=['GET'])
@require_auth
def get_analysis(analysis_id):
    """Get a specific analysis"""
    try:
        analysis = db.get_analysis(analysis_id, request.user['id'])
        if analysis:
            return jsonify({
                'success': True,
                'analysis': analysis
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Analysis not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting analysis: {str(e)}'
        }), 500

@app.route('/api/profile', methods=['GET'])
@require_auth
def get_profile():
    """Get user profile"""
    try:
        profile = db.get_user_profile(request.user['id'])
        return jsonify({
            'success': True,
            'profile': profile or {}
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting profile: {str(e)}'
        }), 500

@app.route('/api/analyses/<int:analysis_id>', methods=['DELETE'])
@require_auth
def delete_analysis(analysis_id):
    """Delete a specific analysis"""
    try:
        success = db.delete_analysis(analysis_id, request.user['id'])
        if success:
            return jsonify({
                'success': True,
                'message': 'Analysis deleted successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Analysis not found or unauthorized'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error deleting analysis: {str(e)}'
        }), 500

@app.route('/api/profile', methods=['POST'])
@require_auth
def update_profile():
    """Update user profile"""
    try:
        data = request.get_json()
        success = db.update_user_profile(
            user_id=request.user['id'],
            preferred_city=data.get('preferred_city'),
            monthly_income=data.get('monthly_income'),
            savings_goal=data.get('savings_goal'),
            marital_status=data.get('marital_status'),
            employment_status=data.get('employment_status'),
            family_members=data.get('family_members'),
            has_financial_commitments=data.get('has_financial_commitments'),
            main_goal=data.get('main_goal'),
            preferences=data.get('preferences', {})
        )
        if success:
            return jsonify({
                'success': True,
                'message': 'Profile updated successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update profile'
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error updating profile: {str(e)}'
        }), 500

# Budget endpoints
@app.route('/api/budget', methods=['POST'])
@require_auth
def set_budget():
    """Set budget for a category"""
    try:
        data = request.get_json()
        category = data.get('category')
        amount = float(data.get('amount', 0))
        
        if not category or amount <= 0:
            return jsonify({
                'success': False,
                'error': 'الفئة والمبلغ مطلوبان'
            }), 400
        
        success = db.set_budget(request.user['id'], category, amount)
        if success:
            return jsonify({
                'success': True,
                'message': 'تم حفظ الميزانية بنجاح'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'فشل حفظ الميزانية'
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error setting budget: {str(e)}'
        }), 500

@app.route('/api/budget', methods=['GET'])
@require_auth
def get_budgets():
    """Get all budgets for user"""
    try:
        budgets = db.get_budgets(request.user['id'])
        return jsonify({
            'success': True,
            'budgets': budgets
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting budgets: {str(e)}'
        }), 500

@app.route('/api/budget/check-alerts', methods=['POST'])
@require_auth
def check_budget_alerts():
    """Check if budget alerts should be sent"""
    try:
        data = request.get_json()
        expenses = data.get('expenses', [])
        
        alerts = []
        category_totals = {}
        
        # Calculate totals by category
        for expense in expenses:
            category = expense.get('category', 'Other')
            amount = expense.get('amount', 0)
            if category not in category_totals:
                category_totals[category] = 0
            category_totals[category] += amount
        
        # Check alerts
        for category, spent in category_totals.items():
            if db.check_budget_alerts(request.user['id'], category, spent):
                budgets = db.get_budgets(request.user['id'])
                budget = budgets.get(category, 0)
                percentage = (spent / budget * 100) if budget > 0 else 0
                alerts.append({
                    'category': category,
                    'spent': spent,
                    'budget': budget,
                    'percentage': round(percentage, 1)
                })
        
        return jsonify({
            'success': True,
            'alerts': alerts
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error checking alerts: {str(e)}'
        }), 500

# Forecast endpoint
@app.route('/api/forecast', methods=['POST'])
@require_auth
def get_forecast():
    """Get expense forecast"""
    try:
        data = request.get_json()
        expenses = data.get('expenses', [])
        months = int(data.get('months', 3))
        
        forecast = forecast_service.forecast_expenses(expenses, months)
        
        return jsonify({
            'success': True,
            'forecast': forecast
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting forecast: {str(e)}'
        }), 500

# Maps analysis endpoint
@app.route('/api/maps/alternatives', methods=['POST'])
@require_auth
def get_cheaper_alternatives():
    """Get cheaper alternatives using Maps analysis"""
    try:
        data = request.get_json()
        category = data.get('category')
        city = data.get('city', 'Riyadh')
        average_spending = float(data.get('average_spending', 0))
        
        if not category:
            return jsonify({
                'success': False,
                'error': 'الفئة مطلوبة'
            }), 400
        
        alternatives = maps_analysis_service.find_cheaper_alternatives(
            category, city, average_spending
        )
        
        return jsonify({
            'success': True,
            'alternatives': alternatives
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error getting alternatives: {str(e)}'
        }), 500

# Export endpoints
@app.route('/api/export/pdf', methods=['POST'])
@require_auth
def export_pdf():
    """Export analysis to PDF"""
    try:
        from flask import Response
        data = request.get_json()
        analysis_data = data.get('analysis_data', {})
        financial_summary = data.get('financial_summary', {})
        user_name = request.user.get('full_name') or request.user.get('username', 'المستخدم')
        
        pdf_bytes = export_service.export_to_pdf(analysis_data, financial_summary, user_name)
        
        return Response(
            pdf_bytes,
            mimetype='application/pdf',
            headers={
                'Content-Disposition': f'attachment; filename=financial_report_{datetime.now().strftime("%Y%m%d")}.pdf'
            }
        )
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error exporting PDF: {str(e)}'
        }), 500

@app.route('/api/export/csv', methods=['POST'])
@require_auth
def export_csv():
    """Export expenses to CSV"""
    try:
        from flask import Response
        data = request.get_json()
        expenses = data.get('expenses', [])
        financial_summary = data.get('financial_summary', {})
        
        csv_content = export_service.export_to_csv(expenses, financial_summary)
        
        return Response(
            csv_content.encode('utf-8-sig'),  # UTF-8 BOM for Excel
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename=expenses_{datetime.now().strftime("%Y%m%d")}.csv'
            }
        )
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error exporting CSV: {str(e)}'
        }), 500

@app.route('/api/sample-data', methods=['GET']) # Sample
def get_sample_data():
    """Get sample data for testing"""
    sample_expenses = [
        {
            "date": "2024-01-15",
            "amount": 120.50,
            "description": "مطعم البرجر",
            "category": "Food"
        },
        {
            "date": "2024-01-16",
            "amount": 80.00,
            "description": "بنزين",
            "category": "Transport"
        },
        {
            "date": "2024-01-17",
            "amount": 200.00,
            "description": "تسوق من السوبرماركت",
            "category": "Food"
        },
        {
            "date": "2024-01-18",
            "amount": 150.00,
            "description": "فاتورة الكهرباء",
            "category": "Utilities"
        },
        {
            "date": "2024-01-19",
            "amount": 300.00,
            "description": "تسوق من المول",
            "category": "Shopping"
        }
    ]
    
    return jsonify({
        'success': True,
        'sample_expenses': sample_expenses
    })

@app.errorhandler(413)
def too_large(e):
    """Handle file too large error"""
    return jsonify({
        'success': False,
        'error': 'الملف كبير جداً. الحد الأقصى 16 ميجابايت'
    }), 413

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'الصفحة غير موجودة'
    }), 404

@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors"""
    return jsonify({
        'success': False,
        'error': 'خطأ داخلي في الخادم'
    }), 500

if __name__ == '__main__':
    # Create .env file if it doesn't exist
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    if not os.path.exists(env_file):
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write('# Gemini API Configuration\n')
            f.write('GEMINI_API_KEY=your_gemini_api_key_here\n')
        print("Created .env file. Please add your Gemini API key.")
    
    print("Starting Mustaharak Financial Advisor API...")
    print("Available endpoints:")
    print("- GET  /api/cities - Get Saudi cities list")
    print("- POST /api/analyze - Analyze expenses")
    print("- GET  /api/health - Health check")
    print("- GET  /api/sample-data - Get sample data")
    print("\nFrontend available at: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
