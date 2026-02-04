// Authentication JavaScript
const API_BASE = 'http://localhost:5000/api';

// Get session token from localStorage
function getSessionToken() {
    return localStorage.getItem('session_token');
}

// Set session token in localStorage
function setSessionToken(token) {
    localStorage.setItem('session_token', token);
}

// Remove session token
function removeSessionToken() {
    localStorage.removeItem('session_token');
    localStorage.removeItem('user');
}

// Get current user from localStorage
function getCurrentUser() {
    const userStr = localStorage.getItem('user');
    return userStr ? JSON.parse(userStr) : null;
}

// Set current user in localStorage
function setCurrentUser(user) {
    localStorage.setItem('user', JSON.stringify(user));
}

// Show error message
function showError(message) {
    const errorDiv = document.getElementById('errorMessage');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
        setTimeout(() => {
            errorDiv.style.display = 'none';
        }, 5000);
    } else {
        alert(message);
    }
}

// Login form handler
const loginForm = document.getElementById('loginForm');
if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;
        
        if (!username || !password) {
            showError('يرجى إدخال اسم المستخدم وكلمة المرور');
            return;
        }
        
        try {
            const response = await fetch(`${API_BASE}/auth/login`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ username, password })
            });
            
            const data = await response.json();
            
            if (data.success) {
                setSessionToken(data.session_token);
                setCurrentUser(data.user);
                window.location.href = 'dashboard.html';
            } else {
                showError(data.error || 'فشل تسجيل الدخول');
            }
        } catch (error) {
            showError('خطأ في الاتصال بالخادم');
            console.error('Login error:', error);
        }
    });
}

// Signup form handler
const signupForm = document.getElementById('signupForm');
if (signupForm) {
    signupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const username = document.getElementById('username').value.trim();
        const email = document.getElementById('email').value.trim();
        const fullName = document.getElementById('fullName').value.trim();
        const password = document.getElementById('password').value;
        const confirmPassword = document.getElementById('confirmPassword').value;
        
        // Get additional profile fields
        const preferredCity = document.getElementById('preferredCity')?.value || '';
        const maritalStatus = document.getElementById('maritalStatus')?.value || '';
        const employmentStatus = document.getElementById('employmentStatus')?.value || '';
        const familyMembers = parseInt(document.getElementById('familyMembers')?.value || '1');
        const hasFinancialCommitments = document.getElementById('hasFinancialCommitments')?.value === 'true';
        const mainGoal = document.getElementById('mainGoal')?.value || '';
        
        if (!username || !email || !password) {
            showError('يرجى إدخال جميع الحقول المطلوبة');
            return;
        }
        
        if (password.length < 6) {
            showError('كلمة المرور يجب أن تكون 6 أحرف على الأقل');
            return;
        }
        
        if (password !== confirmPassword) {
            showError('كلمات المرور غير متطابقة');
            return;
        }
        
        try {
            const response = await fetch(`${API_BASE}/auth/register`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ 
                    username, 
                    email, 
                    password, 
                    full_name: fullName,
                    preferred_city: preferredCity,
                    marital_status: maritalStatus,
                    employment_status: employmentStatus,
                    family_members: familyMembers,
                    has_financial_commitments: hasFinancialCommitments,
                    main_goal: mainGoal
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                setSessionToken(data.session_token);
                setCurrentUser(data.user);
                // Save profile data after registration
                if (preferredCity || maritalStatus || employmentStatus || mainGoal) {
                    try {
                        await apiRequest('/profile', {
                            method: 'POST',
                            body: JSON.stringify({
                                preferred_city: preferredCity,
                                marital_status: maritalStatus,
                                employment_status: employmentStatus,
                                family_members: familyMembers,
                                has_financial_commitments: hasFinancialCommitments,
                                main_goal: mainGoal
                            })
                        });
                    } catch (e) {
                        console.error('Error saving profile:', e);
                    }
                }
                window.location.href = 'dashboard.html';
            } else {
                showError(data.error || 'فشل إنشاء الحساب');
            }
        } catch (error) {
            showError('خطأ في الاتصال بالخادم');
            console.error('Signup error:', error);
        }
    });
}

// Check if user is authenticated
function checkAuth() {
    const token = getSessionToken();
    const user = getCurrentUser();
    
    if (!token || !user) {
        // Redirect to login if not authenticated
        if (!window.location.pathname.includes('login.html') && 
            !window.location.pathname.includes('signup.html')) {
            window.location.href = 'login.html';
        }
        return false;
    }
    
    return true;
}

// Logout function
async function logout() {
    try {
        const token = getSessionToken();
        if (token) {
            await fetch(`${API_BASE}/auth/logout`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                }
            });
        }
    } catch (error) {
        console.error('Logout error:', error);
    } finally {
        removeSessionToken();
        window.location.href = 'login.html';
    }
}

// Make API request with authentication
async function apiRequest(endpoint, options = {}) {
    const token = getSessionToken();
    
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };
    
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    
    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers
    });
    
    if (response.status === 401) {
        // Unauthorized - redirect to login
        removeSessionToken();
        window.location.href = 'login.html';
        return null;
    }
    
    return response.json();
}

