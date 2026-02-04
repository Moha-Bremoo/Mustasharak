# Mustasharak - Smart Financial Advisor | مستشارك المالي الذكي

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8+-green.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.3.3-black.svg)](https://flask.palletsprojects.com/)
[![AI](https://img.shields.io/badge/AI-Gemini%20%7C%20Mistral-orange.svg)](https://ai.google.dev/)

## Overview | نظرة عامة

**Mustasharak** is an intelligent financial planning system designed for the Kingdom of Saudi Arabia. It leverages advanced AI technologies (Google Gemini and local LLM) to analyze personal expenses, provide customized financial recommendations, and create intelligent savings plans while maintaining user privacy through a hybrid architecture.

**مستشارك** هو نظام تخطيط مالي ذكي مصمم للمملكة العربية السعودية. يستخدم تقنيات الذكاء الاصطناعي المتقدمة (Google Gemini و LLM محلي) لتحليل المصروفات الشخصية وتقديم توصيات مالية مخصصة وإنشاء خطط ادخار ذكية مع الحفاظ على خصوصية المستخدم من خلال معمارية هجينة.

---

## Key Features | المميزات الرئيسية

### Core Functionality
- **Multi-format Document Parsing**: Automated extraction from bank statements (PDF, CSV, Excel)
- **Hybrid AI Architecture**: Privacy-first design with local and cloud processing
- **City-specific Cost Analysis**: Customized recommendations based on Saudi Arabian cities
- **Intelligent Categorization**: 7+ expense categories with 300+ keyword matching
- **Financial Forecasting**: Prophet-based prediction of future expenses
- **Investment Recommendations**: Personalized investment advice based on savings potential
- **Subscription Detection**: Automatic identification of recurring payments
- **Alternative Suggestions**: Cheaper merchant alternatives using location data

### الوظائف الأساسية
- **استخراج متعدد الصيغ**: استخراج تلقائي من كشوف البنوك (PDF, CSV, Excel)
- **معمارية ذكاء اصطناعي هجينة**: تصميم يعطي الأولوية للخصوصية مع معالجة محلية وسحابية
- **تحليل حسب المدينة**: توصيات مخصصة بناءً على المدن السعودية
- **تصنيف ذكي**: 7+ فئات مصروفات مع 300+ كلمة مفتاحية
- **التنبؤ المالي**: توقع المصروفات المستقبلية باستخدام Prophet
- **توصيات استثمارية**: نصائح استثمارية مخصصة بناءً على إمكانية الادخار
- **كشف الاشتراكات**: تحديد تلقائي للمدفوعات المتكررة
- **اقتراح بدائل**: بدائل أرخص للمحلات باستخدام بيانات الموقع

---

## Technical Architecture | الهيكل التقني

### System Design | تصميم النظام

```
┌──────────────────────────────────────────────────────────────┐
│                      Frontend Layer                           │
│  HTML5 | CSS3 | Vanilla JS | Multi-page Application          │
└────────────────────┬─────────────────────────────────────────┘
                     │ REST API (JSON)
┌────────────────────▼─────────────────────────────────────────┐
│                   Backend Layer (Flask)                       │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Authentication & Session Management                   │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Multi-layer PDF Parser (Local)                       │   │
│  │  Layer 1: pdfplumber → Layer 2: Tabula-py            │   │
│  │  Layer 3: EasyOCR → Layer 4: Gemini Vision (Cloud)   │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Expense Categorization (Hybrid)                      │   │
│  │  Option 1: Local LLM (Mistral-7B via Ollama)         │   │
│  │  Option 2: Rule-based (300+ keywords)                │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Data Sanitization Layer (Privacy Protection)         │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ AI Enhancement (Cloud - Optional)                    │   │
│  │  Gemini 1.5 Flash: Financial advice & insights       │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Supporting Services (Local)                          │   │
│  │  • Finance Logic  • City Costs  • Forecasting        │   │
│  │  • Investment Advisor  • Export Service              │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│                   Data Layer (SQLite)                         │
│  Users | Profiles | Analyses | Sessions | Budgets            │
└──────────────────────────────────────────────────────────────┘
```

### Privacy-First Architecture | معمارية الخصوصية أولاً

**Privacy Score Levels:**
- **100%**: Full local processing (Local LLM + Rule-based)
- **70%**: Cloud OCR for difficult documents only
- **30%**: Cloud AI for advanced analysis

**مستويات درجة الخصوصية:**
- **100%**: معالجة محلية كاملة (LLM محلي + قائم على القواعد)
- **70%**: OCR سحابي للمستندات الصعبة فقط
- **30%**: ذكاء اصطناعي سحابي للتحليل المتقدم

---

## Technology Stack | المكدس التقني

### Backend Technologies

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| **Framework** | Flask | 2.3.3 | Web server and API |
| **AI - Cloud** | Google Gemini | 1.5 Flash | Advanced financial analysis |
| **AI - Local** | Mistral-7B (Ollama) | Latest | Privacy-preserving categorization |
| **Forecasting** | Prophet | 1.1.4+ | Time series prediction |
| **ML** | scikit-learn | 1.3.0+ | Statistical analysis |
| **Data Processing** | pandas | 1.5.0+ | DataFrame operations |
| **PDF Parsing** | pdfplumber | 0.10.3 | Text-based PDF extraction |
| **PDF Parsing** | PyMuPDF (fitz) | 1.23.8 | Advanced PDF manipulation |
| **PDF Parsing** | Tabula-py | 2.9.0+ | Table extraction from PDF |
| **OCR** | pytesseract | 0.3.10 | Optical character recognition |
| **OCR** | EasyOCR | Latest | Arabic/English OCR |
| **Image Processing** | Pillow | 10.0.1 | Image manipulation |
| **Excel Support** | openpyxl | 3.1.2 | Excel file handling |
| **PDF Export** | reportlab | 4.0.0+ | PDF report generation |
| **Database** | SQLite | Built-in | Local data storage |
| **Security** | werkzeug.security | 2.3.7 | Password hashing |

### Frontend Technologies

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Structure** | HTML5 | Semantic markup |
| **Styling** | CSS3 | Responsive design |
| **Logic** | Vanilla JavaScript | Client-side interactions |
| **Icons** | Font Awesome | UI iconography |
| **Fonts** | Google Fonts (Cairo) | Arabic typography |

---

## Installation | التثبيت

### Prerequisites | المتطلبات الأساسية

```bash
# Required
Python 3.8+
pip (Python package manager)

# Optional (for enhanced privacy)
Ollama (for local LLM)
```

### Setup Instructions | تعليمات الإعداد

#### 1. Clone Repository | استنساخ المشروع

```bash
git clone <repository-url>
cd Mustasharak
```

#### 2. Create Virtual Environment | إنشاء بيئة افتراضية

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on macOS/Linux
source venv/bin/activate
```

#### 3. Install Dependencies | تثبيت التبعيات

```bash
pip install -r requirements.txt
```

#### 4. Configure Environment | إعداد البيئة

```bash
# Create .env file in backend directory
cd backend
cat > .env << EOF
GEMINI_API_KEY=your_gemini_api_key_here
SECRET_KEY=your_secret_key_for_sessions
EOF
```

**Get Gemini API Key:**
1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create new API key
3. Copy and paste into `.env` file

#### 5. Optional: Setup Local LLM | اختياري: إعداد LLM محلي

```bash
# Install Ollama
# Visit: https://ollama.ai/

# Pull Mistral model
ollama pull mistral:7b
```

#### 6. Run Application | تشغيل التطبيق

```bash
# From backend directory
python main.py

# Application will be available at:
# http://localhost:5000
```

---

## API Documentation | توثيق API

### Authentication Endpoints

#### Register User
```http
POST /api/auth/register
Content-Type: application/json

{
  "username": "string",
  "email": "string",
  "password": "string",
  "full_name": "string"
}

Response: { "success": true, "session_token": "string" }
```

#### Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "string",
  "password": "string"
}

Response: { "success": true, "session_token": "string", "user": {...} }
```

### Analysis Endpoints

#### Analyze Expenses
```http
POST /api/analyze
Authorization: Bearer {session_token}
Content-Type: multipart/form-data

Form Data:
  - main_bank_file: File (PDF/CSV/Excel)
  - secondary_bank_file: File (optional)
  - financial_goal: string
  - goal_amount: number
  - city: string
  - marital_status: string
  - employment_status: string
  - family_members: number
  - use_cloud_fallback: boolean

Response: {
  "success": true,
  "data": {
    "analysis_id": number,
    "expenses_count": number,
    "financial_summary": {...},
    "privacy_score": number
  }
}
```

#### Get Analysis History
```http
GET /api/analyses?limit=50
Authorization: Bearer {session_token}

Response: { "success": true, "analyses": [...] }
```

### Profile Endpoints

#### Get Profile
```http
GET /api/profile
Authorization: Bearer {session_token}

Response: { "success": true, "profile": {...} }
```

#### Update Profile
```http
POST /api/profile
Authorization: Bearer {session_token}
Content-Type: application/json

{
  "preferred_city": "string",
  "monthly_income": number,
  "marital_status": "string",
  "family_members": number
}
```

### Utility Endpoints

#### Health Check
```http
GET /api/health

Response: {
  "status": "healthy",
  "gemini_available": boolean,
  "local_llm_available": boolean,
  "services": {...}
}
```

#### Available Cities
```http
GET /api/cities

Response: {
  "success": true,
  "cities": ["الرياض", "جدة", "الدمام", ...]
}
```

---

## Data Processing Pipeline | خط معالجة البيانات

### Document Parsing Workflow

```
Step 1: File Upload Validation
  ├─ Check file type (PDF, CSV, XLSX, XLS)
  ├─ Validate file size (max 16MB)
  └─ Sanitize filename

Step 2: Extraction (Multi-layer)
  ├─ Layer 1: pdfplumber (table extraction)
  ├─ Layer 2: Tabula-py (advanced tables)
  ├─ Layer 3: EasyOCR (scanned documents)
  └─ Layer 4: Gemini Vision (complex layouts)

Step 3: Data Normalization
  ├─ Parse dates (multiple formats)
  ├─ Extract amounts (handle Arabic/English)
  └─ Clean descriptions

Step 4: Categorization
  ├─ Option A: Local LLM (Mistral-7B)
  ├─ Option B: Rule-based (keyword matching)
  └─ Categories: Food, Transport, Shopping, Entertainment,
                 Utilities, Healthcare, Education, Other

Step 5: Data Sanitization (Privacy Layer)
  ├─ Aggregate by category
  ├─ Remove sensitive details
  └─ Generate privacy-safe summary

Step 6: AI Enhancement (Optional)
  ├─ Send sanitized data to Gemini
  ├─ Receive recommendations
  └─ Merge with local analysis

Step 7: Financial Calculations
  ├─ Total expenses by category
  ├─ Compare with city averages
  ├─ Calculate savings potential
  └─ Generate personalized plan

Step 8: Additional Services
  ├─ Forecast future expenses (Prophet)
  ├─ Detect subscriptions
  ├─ Find cheaper alternatives
  └─ Suggest investments

Step 9: Storage & Response
  ├─ Save to local database
  └─ Return comprehensive results
```

---

## Performance Metrics | مقاييس الأداء

### Processing Performance

| Metric | Value | النتيجة |
|--------|-------|---------|
| Average Processing Time | 8-25 seconds | 8-25 ثانية |
| Extraction Accuracy | 85-95% | 85-95% |
| Categorization Accuracy | 85% | 85% |
| Supported File Size | Up to 16MB | حتى 16 ميجابايت |
| Concurrent Users | 50+ | 50+ |

### Expense Categories Coverage

| Category | English Keywords | Arabic Keywords | Total |
|----------|------------------|-----------------|-------|
| Food | 60+ | 40+ | 100+ |
| Transport | 25+ | 20+ | 45+ |
| Shopping | 30+ | 20+ | 50+ |
| Entertainment | 25+ | 15+ | 40+ |
| Utilities | 30+ | 20+ | 50+ |
| Healthcare | 20+ | 15+ | 35+ |
| Education | 15+ | 10+ | 25+ |

---

## Database Schema | مخطط قاعدة البيانات

```sql
-- Users Table
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User Profiles
CREATE TABLE user_profiles (
    user_id INTEGER PRIMARY KEY,
    preferred_city TEXT,
    monthly_income REAL,
    savings_goal REAL,
    marital_status TEXT,
    employment_status TEXT,
    family_members INTEGER,
    has_financial_commitments BOOLEAN,
    main_goal TEXT,
    preferences TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Analyses
CREATE TABLE analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    financial_goal TEXT,
    goal_amount REAL,
    city TEXT,
    expenses_data TEXT,
    financial_summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Sessions
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    session_token TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Budgets
CREATE TABLE budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

---

## Project Structure | هيكل المشروع

```
Mustasharak/
├── backend/
│   ├── main.py                      # Flask application entry point
│   ├── gemini_service.py            # Gemini AI integration
│   ├── local_llm_service.py         # Local LLM (Ollama) integration
│   ├── data_parser.py               # Multi-layer PDF/CSV parser
│   ├── finance_logic.py             # Financial calculations
│   ├── city_costs.py                # City cost indices
│   ├── city_cost_service.py         # City cost API
│   ├── forecast_service.py          # Prophet-based forecasting
│   ├── investment_advisor.py        # Investment recommendations
│   ├── merchant_extractor.py        # Merchant analysis
│   ├── maps_analysis.py             # Location-based analysis
│   ├── maps_alternatives_service.py # Alternative suggestions
│   ├── subscription_service.py      # Subscription detection
│   ├── sanitization_service.py      # Privacy data sanitization
│   ├── export_service.py            # PDF/CSV export
│   ├── database.py                  # SQLite database operations
│   ├── requirements.txt             # Python dependencies
│   └── .env                         # Environment variables (not in repo)
├── frontend/
│   ├── index.html                   # Main upload page
│   ├── login.html                   # Login page
│   ├── signup.html                  # Registration page
│   ├── analysis.html                # Analysis results page
│   ├── dashboard.html               # User dashboard
│   ├── profile.html                 # User profile page
│   ├── style.css                    # Global styles
│   ├── script.js                    # Main JavaScript
│   ├── auth.js                      # Authentication logic
│   └── assets/                      # Images and icons
├── data/
│   └── city_costs.json              # City cost multipliers
├── requirements.txt                 # Project-wide dependencies
├── start.sh                         # Linux/Mac startup script
├── start.bat                        # Windows startup script
└── README.md                        # This file
```

---

## Security Features | ميزات الأمان

### Authentication & Authorization
- Password hashing using `werkzeug.security`
- Session-based authentication with UUID tokens
- Token expiration and validation
- CORS protection with specific origins

### Data Protection
- Local-first data processing
- Sanitization layer before cloud processing
- No storage of raw transaction details in cloud
- SQLite database with local storage only

### File Upload Security
- File type validation (whitelist: PDF, CSV, XLSX, XLS)
- File size limitation (16MB max)
- Secure filename handling
- Temporary file cleanup

---

## Development Roadmap | خارطة الطريق

### Phase 1: Core Features (Completed)
- Multi-format document parsing
- AI-powered expense categorization
- Financial analysis and recommendations
- User authentication and profiles
- City-specific cost analysis

### Phase 2: Enhanced Features (Current)
- Subscription detection
- Investment recommendations
- Expense forecasting
- Cheaper alternative suggestions
- Export functionality (PDF/CSV)

### Phase 3: Planned Features
- Mobile applications (iOS/Android)
- Open Banking API integration
- Family budget sharing
- Chatbot financial advisor
- Annual financial reports
- Multi-language support expansion

### Phase 4: Regional Expansion
- Support for other GCC countries
- Multi-currency support
- Regional bank integrations
- Localized financial advice

---

## Contributing | المساهمة

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## License | الترخيص

This project is licensed under the MIT License - see the LICENSE file for details.

---

## Support | الدعم

For support and questions:
- Create an issue in the repository
- Email: support@mustasharak.com (if available)

---

## Acknowledgments | شكر وتقدير

- Google Gemini AI for advanced natural language processing
- Ollama team for local LLM infrastructure
- Facebook Prophet for time series forecasting
- Saudi Vision 2030 for inspiration in financial inclusion

---

## Technical Notes | ملاحظات تقنية

### System Requirements
- **Operating System**: Windows 10+, macOS 10.14+, Linux (Ubuntu 18.04+)
- **Python**: 3.8 or higher
- **RAM**: Minimum 4GB (8GB recommended for local LLM)
- **Storage**: 2GB free space (10GB+ for local LLM)

### Browser Compatibility
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

### Known Limitations
- Arabic support in some PDF parsers may require additional configuration
- Local LLM requires significant computational resources
- Gemini API requires active internet connection
- Maximum 5 pages per PDF document for vision processing

---

**Version**: 1.0.0  
**Last Updated**: February 2026  
**Maintained by**: Mustasharak Development Team
