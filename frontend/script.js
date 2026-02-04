// Global variables
let manualExpenses = [];

// DOM elements
const expenseForm = document.getElementById('expenseForm');
const uploadSection = document.getElementById('uploadSection');
const loadingSection = document.getElementById('loadingSection');
const resultsSection = document.getElementById('resultsSection');
const submitBtn = document.getElementById('submitBtn');

// Initialize the application
document.addEventListener('DOMContentLoaded', function () {
    initializeApp();
});

function initializeApp() {
    // Set up form event listeners
    expenseForm.addEventListener('submit', handleFormSubmit);

    // Set up file input listeners
    setupFileInputListeners();

    // Add initial manual expense row
    addManualExpense();

    console.log('Mustaharak Financial Advisor initialized');
}

function setupFileInputListeners() {
    const fileInputs = document.querySelectorAll('.file-input');

    fileInputs.forEach(input => {
        // Make the display div clickable
        const display = input.nextElementSibling;
        if (display) {
            display.addEventListener('click', function (e) {
                e.preventDefault();
                input.click();
            });
        }

        // Update display when file is selected
        input.addEventListener('change', function (e) {
            const file = e.target.files[0];
            if (file) {
                updateFileDisplay(this);
            }
        });
    });
}

function updateFileDisplay(input) {
    const file = input.files[0];
    const display = input.nextElementSibling;
    const text = display.querySelector('.file-text');
    const icon = display.querySelector('i');

    // Check if delete button already exists
    let deleteBtn = display.querySelector('.delete-file-btn');

    if (file) {
        // Show file name with proper formatting
        const fileName = file.name.length > 40 ? file.name.substring(0, 37) + '...' : file.name;
        text.textContent = fileName;
        text.title = file.name; // Full name on hover
        display.style.borderColor = '#27ae60';
        display.style.backgroundColor = '#d5f4e6';
        if (icon) {
            icon.className = 'fas fa-file-check';
            icon.style.color = '#27ae60';
        }

        // Add delete button if it doesn't exist
        if (!deleteBtn) {
            deleteBtn = document.createElement('button');
            deleteBtn.className = 'delete-file-btn';
            deleteBtn.innerHTML = '<i class="fas fa-times"></i>';
            deleteBtn.title = 'حذف الملف';
            deleteBtn.onclick = function (e) {
                e.stopPropagation();
                input.value = '';
                updateFileDisplay(input);
            };
            display.appendChild(deleteBtn);
        }
    } else {
        // Reset display
        const defaultText = input.id === 'mainBankFile' ? 'اختر ملف المصاريف الرئيسي' : 'اختر ملف من بنك آخر';
        text.textContent = defaultText;
        display.style.borderColor = '#bdc3c7';
        display.style.backgroundColor = '#f8f9fa';
        if (icon) {
            icon.className = 'fas fa-cloud-upload-alt';
            icon.style.color = '#667eea';
        }

        // Remove delete button if it exists
        if (deleteBtn) {
            deleteBtn.remove();
        }
    }
}

function addManualExpense() {
    const container = document.querySelector('.manual-expenses-container');
    const expenseItem = document.createElement('div');
    expenseItem.className = 'manual-expense-item';

    expenseItem.innerHTML = `
        <input type="text" placeholder="وصف المصروف" class="expense-description">
        <input type="number" placeholder="المبلغ" class="expense-amount" step="0.01">
        <select class="expense-category">
            <option value="Food">طعام</option>
            <option value="Transport">مواصلات</option>
            <option value="Shopping">تسوق</option>
            <option value="Entertainment">ترفيه</option>
            <option value="Utilities">مرافق</option>
            <option value="Healthcare">صحة</option>
            <option value="Education">تعليم</option>
            <option value="Other">أخرى</option>
        </select>
        <button type="button" class="remove-expense-btn" onclick="removeManualExpense(this)">
            <i class="fas fa-trash"></i>
        </button>
    `;

    container.appendChild(expenseItem);
}

function removeManualExpense(button) {
    const container = document.querySelector('.manual-expenses-container');
    if (container.children.length > 1) {
        button.closest('.manual-expense-item').remove();
    }
}

function collectManualExpenses() {
    const expenses = [];
    const expenseItems = document.querySelectorAll('.manual-expense-item');

    expenseItems.forEach(item => {
        const description = item.querySelector('.expense-description').value.trim();
        const amount = parseFloat(item.querySelector('.expense-amount').value) || 0;
        const category = item.querySelector('.expense-category').value;

        if (description && amount > 0) {
            expenses.push({
                date: new Date().toISOString().split('T')[0],
                description: description,
                amount: amount,
                category: category
            });
        }
    });

    return expenses;
}

async function handleFormSubmit(e) {
    e.preventDefault();

    // Validate form
    if (!validateForm()) {
        return;
    }

    // Show loading
    showLoading();

    try {
        // Collect form data
        const formData = new FormData();

        // Add files
        const mainFile = document.getElementById('mainBankFile').files[0];
        const secondaryFile = document.getElementById('secondaryBankFile').files[0];

        if (mainFile) {
            formData.append('main_bank_file', mainFile);
        }

        if (secondaryFile) {
            formData.append('secondary_bank_file', secondaryFile);
        }

        // Add manual expenses
        const manualExpenses = collectManualExpenses();
        if (manualExpenses.length > 0) {
            formData.append('manual_expenses', JSON.stringify(manualExpenses));
        }

        // Add other form data
        formData.append('financial_goal', document.getElementById('financialGoal').value);
        formData.append('goal_amount', document.getElementById('goalAmount').value);
        formData.append('city', document.getElementById('city').value);

        // Add additional profile fields
        formData.append('marital_status', document.getElementById('maritalStatus').value);
        formData.append('employment_status', document.getElementById('employmentStatus').value);
        formData.append('family_members', document.getElementById('familyMembers').value);
        formData.append('has_financial_commitments', document.getElementById('hasFinancialCommitments').value);

        // Add privacy toggle
        const useCloudFallback = document.getElementById('useCloudFallback').checked;
        formData.append('use_cloud_fallback', useCloudFallback);

        // Send request with authentication
        const token = getSessionToken();
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });

        const result = await response.json();

        if (result.success) {
            showResults(result.data);
        } else {
            showError(result.error || 'حدث خطأ غير متوقع');
        }

    } catch (error) {
        console.error('Error:', error);
        showError('خطأ في الاتصال بالخادم');
    } finally {
        hideLoading();
    }
}

function validateForm() {
    const financialGoal = document.getElementById('financialGoal').value;
    const goalAmount = document.getElementById('goalAmount').value;
    const city = document.getElementById('city').value;
    const mainFile = document.getElementById('mainBankFile').files[0];
    const secondaryFile = document.getElementById('secondaryBankFile').files[0];
    const manualExpenses = collectManualExpenses();

    if (!financialGoal) {
        alert('يرجى اختيار الهدف المالي');
        return false;
    }

    if (!goalAmount || parseFloat(goalAmount) <= 0) {
        alert('يرجى إدخال مبلغ صحيح للهدف المالي');
        return false;
    }

    if (!city) {
        alert('يرجى اختيار المدينة');
        return false;
    }

    if (!mainFile && !secondaryFile && manualExpenses.length === 0) {
        alert('يرجى رفع ملف مصاريف أو إدخال مصاريف يدوياً');
        return false;
    }

    return true;
}

function showLoading() {
    uploadSection.style.display = 'none';
    resultsSection.style.display = 'none';
    loadingSection.style.display = 'block';
    submitBtn.disabled = true;

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function hideLoading() {
    loadingSection.style.display = 'none';
    submitBtn.disabled = false;
}

function showResults(data) {
    uploadSection.style.display = 'none';
    resultsSection.style.display = 'block';
    loadingSection.style.display = 'none';

    const resultsContent = document.getElementById('resultsContent');
    resultsContent.innerHTML = generateResultsHTML(data);

    // Update privacy score
    const privacyScoreValue = document.getElementById('privacyScoreValue');
    const privacyScoreBadge = document.getElementById('privacyScoreBadge');
    if (privacyScoreValue && data.privacy_score !== undefined) {
        privacyScoreValue.textContent = data.privacy_score;

        // Change color based on score
        if (data.privacy_score >= 90) {
            privacyScoreBadge.style.background = '#e8f5e9';
            privacyScoreBadge.style.color = '#2e7d32';
        } else if (data.privacy_score >= 60) {
            privacyScoreBadge.style.background = '#fff3e0';
            privacyScoreBadge.style.color = '#ef6c00';
        } else {
            privacyScoreBadge.style.background = '#ffebee';
            privacyScoreBadge.style.color = '#c62828';
        }
    }

    // Scroll to results
    setTimeout(() => {
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

function generateResultsHTML(data) {
    const summary = data.financial_summary;
    const basicMetrics = summary.basic_metrics;
    const savingsPlan = summary.savings_plan;
    const insights = summary.insights;

    return `
        <div class="result-card">
            <h3><i class="fas fa-chart-pie"></i> ملخص المصاريف</h3>
            <div class="value">${basicMetrics.total_expenses.toLocaleString('en-US')} ريال</div>
            <div class="description">إجمالي المصاريف المحللة</div>
            <div class="mt-20">
                <strong>متوسط شهري:</strong> ${basicMetrics.monthly_average.toLocaleString('en-US')} ريال<br>
                <strong>عدد المعاملات:</strong> ${basicMetrics.expense_count}
            </div>
        </div>
        
        <div class="result-card">
            <h3><i class="fas fa-percentage"></i> توزيع المصاريف</h3>
            <div class="value">${basicMetrics.essential_vs_non_essential.essential_percentage}%</div>
            <div class="description">نسبة المصاريف الأساسية</div>
            <div class="mt-20">
                <strong>أساسية:</strong> ${basicMetrics.essential_vs_non_essential.essential.toLocaleString('en-US')} ريال<br>
                <strong>ثانوية:</strong> ${basicMetrics.essential_vs_non_essential.non_essential.toLocaleString('en-US')} ريال
            </div>
        </div>
        
        <div class="result-card">
            <h3><i class="fas fa-target"></i> خطة الادخار</h3>
            <div class="value">${savingsPlan.recommended_monthly_savings.toLocaleString('en-US')} ريال</div>
            <div class="description">الادخار الشهري المقترح</div>
            <div class="mt-20">
                <strong>الهدف:</strong> ${savingsPlan.financial_goal}<br>
                <strong>المبلغ:</strong> ${savingsPlan.goal_amount.toLocaleString('en-US')} ريال<br>
                <strong>المدة:</strong> ${savingsPlan.estimated_months_to_goal} شهر
            </div>
        </div>
        
        <div class="result-card">
            <h3><i class="fas fa-lightbulb"></i> التوصيات المالية</h3>
            <ul class="insights-list">
                ${insights.map(insight => `<li><i class="fas fa-check-circle"></i> ${insight}</li>`).join('')}
            </ul>
        </div>
        
        <div class="result-card">
            <h3><i class="fas fa-chart-bar"></i> أكثر فئات الصرف</h3>
            <div class="category-breakdown">
                ${Object.entries(basicMetrics.category_breakdown)
            .sort(([, a], [, b]) => b - a)
            .slice(0, 5)
            .map(([category, amount]) => `
                        <div class="category-item">
                            <span class="category-name">${getCategoryName(category)}</span>
                            <span class="category-amount">${amount.toLocaleString('en-US')} ريال</span>
                        </div>
                    `).join('')}
            </div>
        </div>
        
        <div class="result-card">
            <h3><i class="fas fa-city"></i> المدينة المحددة</h3>
            <div class="value">${summary.city_adjustment.city}</div>
            <div class="description">المدينة المحددة</div>
            <div class="mt-20">
                <strong>معامل التكلفة:</strong> ${summary.city_adjustment.cost_multiplier}<br>
                <strong>المجموع المعدل:</strong> ${summary.city_adjustment.adjusted_total.toLocaleString('en-US')} ريال
            </div>
        </div>
        
    `;
}

function getCategoryName(category) {
    const categoryNames = {
        'Food': 'طعام',
        'Transport': 'مواصلات',
        'Shopping': 'تسوق',
        'Entertainment': 'ترفيه',
        'Utilities': 'مرافق',
        'Healthcare': 'صحة',
        'Education': 'تعليم',
        'Other': 'أخرى'
    };
    return categoryNames[category] || category;
}

function showError(message) {
    alert(`خطأ: ${message}`);
}

function toggleUploadSection() {
    if (uploadSection.style.display === 'none') {
        showUploadSection();
    } else {
        uploadSection.style.display = 'none';
        const toggleBtn = document.getElementById('toggleUploadBtn');
        if (toggleBtn) {
            toggleBtn.innerHTML = '<i class="fas fa-chevron-down"></i> إظهار';
        }
    }
}

function showUploadSection() {
    uploadSection.style.display = 'flex';
    const toggleBtn = document.getElementById('toggleUploadBtn');
    if (toggleBtn) {
        toggleBtn.style.display = 'block';
        toggleBtn.innerHTML = '<i class="fas fa-chevron-up"></i> إخفاء';
    }
    // Scroll to upload section
    setTimeout(() => {
        uploadSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

function resetForm() {
    // Reset form
    expenseForm.reset();

    // Clear file displays
    const mainFileInput = document.getElementById('mainBankFile');
    const secondaryFileInput = document.getElementById('secondaryBankFile');
    if (mainFileInput) {
        mainFileInput.value = '';
        updateFileDisplay(mainFileInput);
    }
    if (secondaryFileInput) {
        secondaryFileInput.value = '';
        updateFileDisplay(secondaryFileInput);
    }

    // Reset manual expenses
    const container = document.querySelector('.manual-expenses-container');
    container.innerHTML = '';
    addManualExpense();

    // Show upload section and hide results
    uploadSection.style.display = 'flex';
    resultsSection.style.display = 'none';
    loadingSection.style.display = 'none';

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Modal functions
function showAbout() {
    document.getElementById('aboutModal').style.display = 'block';
}

function showHelp() {
    document.getElementById('helpModal').style.display = 'block';
}

function showPrivacy() {
    document.getElementById('privacyModal').style.display = 'block';
}

function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Close modal when clicking outside
window.onclick = function (event) {
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
}

// Utility functions
function formatCurrency(amount) {
    return new Intl.NumberFormat('ar-SA', {
        style: 'currency',
        currency: 'SAR',
        minimumFractionDigits: 2
    }).format(amount);
}

function formatNumber(number) {
    return new Intl.NumberFormat('ar-SA').format(number);
}

// Sample data for testing
async function loadSampleData() {
    try {
        const response = await fetch('/api/sample-data');
        const data = await response.json();

        if (data.success) {
            // You can use this for testing
            console.log('Sample data loaded:', data.sample_expenses);
        }
    } catch (error) {
        console.error('Error loading sample data:', error);
    }
}

// Load sample data on page load for testing
document.addEventListener('DOMContentLoaded', loadSampleData);
