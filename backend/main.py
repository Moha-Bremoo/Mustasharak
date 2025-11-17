from flask import Flask, request, jsonify, send_from_directory, session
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
data_parser = DataParser()
city_costs = CityCosts()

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

finance_logic = FinanceLogic()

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
                filename = secure_filename(main_file.filename)
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                main_file.save(file_path)
                
                file_extension = filename.rsplit('.', 1)[1].lower()
                expenses = data_parser.parse_file(file_path, file_extension)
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
                
                file_extension = filename.rsplit('.', 1)[1].lower()
                expenses = data_parser.parse_file(file_path, file_extension)
                all_expenses.extend(expenses)
                
                # Clean up temporary file
                os.remove(file_path)
        
        # Add manual expenses
        all_expenses.extend(manual_expenses)
        
        # Categorize all expenses
        all_expenses = data_parser.categorize_expenses(all_expenses)
        
        # Get AI analysis if available
        ai_analysis = {}
        if GEMINI_AVAILABLE and gemini_service:
            try:
                ai_analysis = gemini_service.analyze_expenses(all_expenses, financial_goal, city)
            except Exception as e:
                print(f"AI analysis failed: {e}")
                ai_analysis = {}
        
        # Calculate financial summary
        financial_summary = finance_logic.calculate_financial_summary(
            all_expenses, financial_goal, goal_amount, city, ai_analysis
        )
        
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
                'ai_available': GEMINI_AVAILABLE,
                'processed_files': {
                    'main_bank': 'main_bank_file' in request.files and request.files['main_bank_file'].filename,
                    'secondary_bank': 'secondary_bank_file' in request.files and request.files['secondary_bank_file'].filename,
                    'manual_expenses': len(manual_expenses) > 0
                }
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"Error in analyze_expenses: {e}")
        return jsonify({
            'success': False,
            'error': f'Error analyzing expenses: {str(e)}'
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'gemini_available': GEMINI_AVAILABLE,
        'services': {
            'data_parser': 'available',
            'finance_logic': 'available',
            'city_costs': 'available',
            'gemini_service': 'available' if GEMINI_AVAILABLE else 'unavailable'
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
