import sqlite3
import os
import hashlib
import secrets
from datetime import datetime
from typing import Optional, Dict, List, Any
import json

class Database:
    def __init__(self, db_path: str = 'financial_planner.db'):
        """Initialize database connection"""
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        ''')
        
        # Sessions table for authentication
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # Financial analyses table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                financial_goal TEXT NOT NULL,
                goal_amount REAL NOT NULL,
                city TEXT NOT NULL,
                expenses_data TEXT NOT NULL,
                financial_summary TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # User profiles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                preferred_city TEXT,
                monthly_income REAL,
                savings_goal REAL,
                marital_status TEXT,
                employment_status TEXT,
                family_members INTEGER,
                has_financial_commitments INTEGER DEFAULT 0,
                main_goal TEXT,
                preferences TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # Add new columns if they don't exist (for existing databases)
        try:
            cursor.execute('ALTER TABLE user_profiles ADD COLUMN marital_status TEXT')
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        try:
            cursor.execute('ALTER TABLE user_profiles ADD COLUMN employment_status TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE user_profiles ADD COLUMN family_members INTEGER')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE user_profiles ADD COLUMN has_financial_commitments INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE user_profiles ADD COLUMN main_goal TEXT')
        except sqlite3.OperationalError:
            pass
        
        # Budget tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                budget_amount REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id, category)
            )
        ''')
        
        # Budget alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS budget_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                alert_percentage REAL NOT NULL,
                alert_sent INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # City costs cache table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS city_costs_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city_name TEXT UNIQUE NOT NULL,
                cost_data TEXT NOT NULL,
                multiplier REAL NOT NULL,
                cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            salt, stored_hash = password_hash.split(':')
            computed_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            return computed_hash == stored_hash
        except:
            return False
    
    def create_user(self, username: str, email: str, password: str, full_name: str = None) -> Optional[int]:
        """Create a new user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            password_hash = self.hash_password(password)
            
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, full_name)
                VALUES (?, ?, ?, ?)
            ''', (username, email, password_hash, full_name))
            
            user_id = cursor.lastrowid
            
            # Create default profile
            cursor.execute('''
                INSERT INTO user_profiles (user_id, preferences)
                VALUES (?, ?)
            ''', (user_id, json.dumps({})))
            
            conn.commit()
            conn.close()
            return user_id
        except sqlite3.IntegrityError:
            return None
        except Exception as e:
            print(f"Error creating user: {e}")
            return None
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return user data"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, email, password_hash, full_name
                FROM users
                WHERE username = ? OR email = ?
            ''', (username, username))
            
            user = cursor.fetchone()
            conn.close()
            
            if user and self.verify_password(password, user['password_hash']):
                # Update last login
                conn = self.get_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE users SET last_login = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (user['id'],))
                conn.commit()
                conn.close()
                
                return {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'full_name': user['full_name']
                }
            return None
        except Exception as e:
            print(f"Error authenticating user: {e}")
            return None
    
    def create_session(self, user_id: int, expires_hours: int = 24) -> str:
        """Create a session token for user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            session_token = secrets.token_urlsafe(32)
            expires_at = datetime.now().timestamp() + (expires_hours * 3600)
            
            cursor.execute('''
                INSERT INTO sessions (user_id, session_token, expires_at)
                VALUES (?, ?, datetime(?, 'unixepoch'))
            ''', (user_id, session_token, expires_at))
            
            conn.commit()
            conn.close()
            return session_token
        except Exception as e:
            print(f"Error creating session: {e}")
            return None
    
    def validate_session(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Validate session token and return user data"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT s.user_id, u.username, u.email, u.full_name
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.session_token = ? AND s.expires_at > datetime('now')
            ''', (session_token,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    'id': result['user_id'],
                    'username': result['username'],
                    'email': result['email'],
                    'full_name': result['full_name']
                }
            return None
        except Exception as e:
            print(f"Error validating session: {e}")
            return None
    
    def delete_session(self, session_token: str):
        """Delete a session token"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DELETE FROM sessions WHERE session_token = ?', (session_token,))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error deleting session: {e}")
    
    def save_analysis(self, user_id: int, financial_goal: str, goal_amount: float,
                     city: str, expenses_data: List[Dict], financial_summary: Dict) -> Optional[int]:
        """Save financial analysis to database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO analyses (user_id, financial_goal, goal_amount, city, expenses_data, financial_summary)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                financial_goal,
                goal_amount,
                city,
                json.dumps(expenses_data),
                json.dumps(financial_summary)
            ))
            
            analysis_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return analysis_id
        except Exception as e:
            print(f"Error saving analysis: {e}")
            return None
    
    def get_user_analyses(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all analyses for a user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, financial_goal, goal_amount, city, financial_summary, created_at
                FROM analyses
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (user_id, limit))
            
            analyses = []
            for row in cursor.fetchall():
                analyses.append({
                    'id': row['id'],
                    'financial_goal': row['financial_goal'],
                    'goal_amount': row['goal_amount'],
                    'city': row['city'],
                    'financial_summary': json.loads(row['financial_summary']),
                    'created_at': row['created_at']
                })
            
            conn.close()
            return analyses
        except Exception as e:
            print(f"Error getting user analyses: {e}")
            return []
    
    def get_analysis(self, analysis_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific analysis"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, financial_goal, goal_amount, city, expenses_data, financial_summary, created_at
                FROM analyses
                WHERE id = ? AND user_id = ?
            ''', (analysis_id, user_id))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'id': row['id'],
                    'financial_goal': row['financial_goal'],
                    'goal_amount': row['goal_amount'],
                    'city': row['city'],
                    'expenses_data': json.loads(row['expenses_data']),
                    'financial_summary': json.loads(row['financial_summary']),
                    'created_at': row['created_at']
                }
            return None
        except Exception as e:
            print(f"Error getting analysis: {e}")
            return None
    
    def update_user_profile(self, user_id: int, **kwargs) -> bool:
        """Update user profile"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get existing profile
            cursor.execute('SELECT preferences FROM user_profiles WHERE user_id = ?', (user_id,))
            profile = cursor.fetchone()
            
            if profile:
                preferences = json.loads(profile['preferences']) if profile['preferences'] else {}
                if 'preferences' in kwargs and isinstance(kwargs['preferences'], dict):
                    preferences.update(kwargs['preferences'])
                
                cursor.execute('''
                    UPDATE user_profiles
                    SET preferred_city = ?,
                        monthly_income = ?,
                        savings_goal = ?,
                        marital_status = ?,
                        employment_status = ?,
                        family_members = ?,
                        has_financial_commitments = ?,
                        main_goal = ?,
                        preferences = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                ''', (
                    kwargs.get('preferred_city'),
                    kwargs.get('monthly_income'),
                    kwargs.get('savings_goal'),
                    kwargs.get('marital_status'),
                    kwargs.get('employment_status'),
                    kwargs.get('family_members'),
                    1 if kwargs.get('has_financial_commitments') else 0,
                    kwargs.get('main_goal'),
                    json.dumps(preferences),
                    user_id
                ))
            else:
                cursor.execute('''
                    INSERT INTO user_profiles (user_id, preferred_city, monthly_income, savings_goal, 
                                             marital_status, employment_status, family_members, 
                                             has_financial_commitments, main_goal, preferences)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user_id,
                    kwargs.get('preferred_city'),
                    kwargs.get('monthly_income'),
                    kwargs.get('savings_goal'),
                    kwargs.get('marital_status'),
                    kwargs.get('employment_status'),
                    kwargs.get('family_members'),
                    1 if kwargs.get('has_financial_commitments') else 0,
                    kwargs.get('main_goal'),
                    json.dumps(kwargs.get('preferences', {}))
                ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error updating profile: {e}")
            return False
    
    def delete_analysis(self, analysis_id: int, user_id: int) -> bool:
        """Delete an analysis"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM analyses
                WHERE id = ? AND user_id = ?
            ''', (analysis_id, user_id))
            conn.commit()
            deleted = cursor.rowcount > 0
            conn.close()
            return deleted
        except Exception as e:
            print(f"Error deleting analysis: {e}")
            return False
    
    def get_user_profile(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user profile"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT preferred_city, monthly_income, savings_goal, marital_status,
                       employment_status, family_members, has_financial_commitments,
                       main_goal, preferences, updated_at
                FROM user_profiles
                WHERE user_id = ?
            ''', (user_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'preferred_city': row['preferred_city'],
                    'monthly_income': row['monthly_income'],
                    'savings_goal': row['savings_goal'],
                    'marital_status': row['marital_status'],
                    'employment_status': row['employment_status'],
                    'family_members': row['family_members'],
                    'has_financial_commitments': bool(row['has_financial_commitments']),
                    'main_goal': row['main_goal'],
                    'preferences': json.loads(row['preferences']) if row['preferences'] else {},
                    'updated_at': row['updated_at']
                }
            return None
        except Exception as e:
            print(f"Error getting profile: {e}")
            return None
    
    def set_budget(self, user_id: int, category: str, budget_amount: float) -> bool:
        """Set budget for a category"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO budgets (user_id, category, budget_amount, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ''', (user_id, category, budget_amount))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error setting budget: {e}")
            return False
    
    def get_budgets(self, user_id: int) -> Dict[str, float]:
        """Get all budgets for user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT category, budget_amount FROM budgets WHERE user_id = ?
            ''', (user_id,))
            
            budgets = {row['category']: row['budget_amount'] for row in cursor.fetchall()}
            conn.close()
            return budgets
        except Exception as e:
            print(f"Error getting budgets: {e}")
            return {}
    
    def check_budget_alerts(self, user_id: int, category: str, spent: float) -> bool:
        """Check if budget alert should be sent (80% threshold)"""
        try:
            budgets = self.get_budgets(user_id)
            if category not in budgets:
                return False
            
            budget = budgets[category]
            percentage = (spent / budget) * 100 if budget > 0 else 0
            
            if percentage >= 80:
                # Check if alert already sent today
                conn = self.get_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id FROM budget_alerts 
                    WHERE user_id = ? AND category = ? AND alert_percentage >= 80
                    AND date(created_at) = date('now')
                ''', (user_id, category))
                
                if not cursor.fetchone():
                    # Send alert
                    cursor.execute('''
                        INSERT INTO budget_alerts (user_id, category, alert_percentage)
                        VALUES (?, ?, ?)
                    ''', (user_id, category, percentage))
                    conn.commit()
                    conn.close()
                    return True
                
                conn.close()
            
            return False
        except Exception as e:
            print(f"Error checking budget alert: {e}")
            return False
    
    def cache_city_costs(self, city_name: str, cost_data: Dict[str, Any], multiplier: float, days: int = 7):
        """Cache city cost data"""
        try:
            from datetime import timedelta
            conn = self.get_connection()
            cursor = conn.cursor()
            
            expires_at = datetime.now() + timedelta(days=days)
            
            cursor.execute('''
                INSERT OR REPLACE INTO city_costs_cache 
                (city_name, cost_data, multiplier, cached_at, expires_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)
            ''', (city_name, json.dumps(cost_data), multiplier, expires_at.strftime('%Y-%m-%d %H:%M:%S')))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error caching city costs: {e}")
    
    def get_cached_city_costs(self, city_name: str) -> Optional[Dict[str, Any]]:
        """Get cached city cost data if not expired"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT cost_data, multiplier FROM city_costs_cache
                WHERE city_name = ? AND expires_at > datetime('now')
            ''', (city_name,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'cost_data': json.loads(row['cost_data']),
                    'multiplier': row['multiplier']
                }
            return None
        except Exception as e:
            print(f"Error getting cached city costs: {e}")
            return None
    
    def get_cached_city_costs(self, city_name: str) -> Optional[Dict[str, Any]]:
        """Get cached city cost data if not expired"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT cost_data, multiplier FROM city_costs_cache
                WHERE city_name = ? AND expires_at > datetime('now')
            ''', (city_name,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'cost_data': json.loads(row['cost_data']),
                    'multiplier': row['multiplier']
                }
            return None
        except Exception as e:
            print(f"Error getting cached city costs: {e}")
            return None

