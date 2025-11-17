# مستشارك المالي الذكي - Mustaharak

![Mustaharak Logo](https://img.shields.io/badge/Mustaharak-Financial%20Advisor-blue?style=for-the-badge&logo=chart-line)

## 📋 نظرة عامة

**مستشارك المالي الذكي (Mustaharak)** هو نظام ذكي متطور لتحليل المصاريف المالية وتقديم توصيات مالية مخصصة للمستخدمين في المملكة العربية السعودية. يستخدم النظام الذكاء الاصطناعي (Gemini API) لتحليل أنماط الإنفاق ووضع خطط ادخار ذكية لتحقيق الأهداف المالية.

## ✨ المميزات الرئيسية

- 🧠 **تحليل ذكي للمصاريف** باستخدام الذكاء الاصطناعي
- 📊 **تحليل شامل** للمصاريف من ملفات البنوك (PDF, CSV, Excel)
- 🏙️ **تخصيص حسب المدينة** مع مراعاة تكلفة المعيشة في المدن السعودية
- 🎯 **خطط ادخار مخصصة** لتحقيق الأهداف المالية المختلفة
- 🌐 **واجهة عربية كاملة** سهلة الاستخدام
- 📱 **تصميم متجاوب** يعمل على جميع الأجهزة
- 🔒 **خصوصية البيانات** مع معالجة محلية للبيانات الحساسة

## 🏗️ هيكل المشروع

```
smart-financial-planner-pro/
│
├── backend/
│   ├── main.py                # نقطة دخول Flask API الرئيسية
│   ├── gemini_service.py      # خدمة التواصل مع Gemini API
│   ├── data_parser.py         # معالج ملفات PDF/CSV
│   ├── city_costs.py          # مؤشر تكلفة المعيشة للمدن السعودية
│   ├── finance_logic.py       # منطق التصنيف وخطط الادخار
│   └── requirements.txt       # جميع التبعيات
│
├── frontend/
│   ├── index.html             # واجهة المستخدم العربية
│   ├── style.css              # التصميم الحديث والحد الأدنى
│   ├── script.js              # معالجة التفاعلات واستدعاءات API
│   └── assets/                # أيقونات أو رسوم توضيحية
│
├── data/
│   ├── city_costs.json        # ملف JSON لمعاملات تكلفة المعيشة حسب المدينة
│   └── example_files/
│       ├── expenses_sample.csv
│       └── bank2_sample.csv
│
└── README.md
```

## 🛠️ التقنيات المستخدمة

### Frontend
- **HTML5** - هيكل الصفحة
- **CSS3** - التصميم والرسوم المتحركة
- **JavaScript (Vanilla)** - التفاعل والوظائف
- **Font Awesome** - الأيقونات
- **Google Fonts (Cairo)** - الخطوط العربية

### Backend
- **Python 3.8+** - لغة البرمجة الرئيسية
- **Flask** - إطار عمل الويب
- **Google Generative AI** - محرك الذكاء الاصطناعي
- **Pandas** - معالجة البيانات
- **PyMuPDF/pdfplumber** - استخراج البيانات من PDF
- **python-dotenv** - إدارة متغيرات البيئة

## 🚀 التثبيت والتشغيل

### المتطلبات الأساسية
- Python 3.8 أو أحدث
- مفتاح API من Google Gemini
- متصفح ويب حديث

### خطوات التثبيت

1. **استنساخ المشروع**
   ```bash
   git clone <repository-url>
   cd smart-financial-planner-pro
   ```

2. **إنشاء بيئة افتراضية**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **تثبيت التبعيات**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **إعداد متغيرات البيئة**
   ```bash
   # إنشاء ملف .env في مجلد backend
   echo "GEMINI_API_KEY=your_gemini_api_key_here" > .env
   ```

5. **تشغيل الخادم**
   ```bash
   python main.py
   ```

6. **فتح التطبيق**
   ```
   افتح المتصفح وانتقل إلى: http://localhost:5000
   ```
## 🚀 النشر

### النشر على Render

1. **إنشاء حساب Render**
   - انتقل إلى [render.com](https://render.com)
   - أنشئ حساب جديد

2. **ربط المستودع**
   - اربط حساب GitHub
   - اختر المستودع

3. **إعداد متغيرات البيئة**
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

4. **إعدادات البناء**
   ```
   Build Command: pip install -r backend/requirements.txt
   Start Command: cd backend && python main.py
   ```


