from typing import Dict, List, Any
import json
from city_costs import CityCosts

class FinanceLogic:
    def __init__(self):
        """Initialize finance logic with city costs"""
        self.city_costs = CityCosts()
    
    def calculate_financial_summary(self, expenses: List[Dict[str, Any]], 
                                 financial_goal: str, goal_amount: float, 
                                 city: str, ai_analysis: Dict[str, Any],
                                 user_profile: Dict[str, Any] = None,
                                 subscriptions: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Calculate comprehensive financial summary"""
        try:
            # Adjust expenses based on city cost of living
            adjusted_expenses = self.city_costs.adjust_expenses_by_city(expenses, city)
            
            # Calculate basic metrics
            basic_metrics = self._calculate_basic_metrics(adjusted_expenses)
            
            # Calculate savings plan
            savings_plan = self._calculate_savings_plan(
                basic_metrics, financial_goal, goal_amount, city
            )
            
            # Generate insights
            insights = self._generate_insights(basic_metrics, savings_plan, ai_analysis)
            
            # Create comprehensive summary
            summary = {
                "basic_metrics": basic_metrics,
                "savings_plan": savings_plan,
                "insights": insights,
                "city_adjustment": {
                    "city": city,
                    "cost_multiplier": self.city_costs.get_cost_multiplier(city),
                    "adjusted_total": sum(exp.get('amount', 0) for exp in adjusted_expenses)
                },
                "ai_analysis": ai_analysis
            }
            
            return summary
            
        except Exception as e:
            print(f"Error in financial calculation: {e}")
            return self._get_error_summary()
    
    def _calculate_basic_metrics(self, expenses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate basic financial metrics"""
        if not expenses:
            return {
                "total_expenses": 0,
                "monthly_average": 0,
                "category_breakdown": {},
                "essential_vs_non_essential": {"essential": 0, "non_essential": 0},
                "expense_count": 0
            }
        
        # Calculate total expenses - ensure amounts are numeric
        total_expenses = 0
        for exp in expenses:
            amount = exp.get('amount', 0)
            # Convert to float if it's a string
            if isinstance(amount, str):
                try:
                    amount = float(amount.replace(',', ''))
                except (ValueError, AttributeError):
                    amount = 0
            elif not isinstance(amount, (int, float)):
                amount = 0
            total_expenses += float(amount) if amount else 0
        
        # Calculate monthly average
        dates = [exp.get('date', '') for exp in expenses if exp.get('date')]
        # Filter valid dates (YYYY-MM-DD format)
        valid_dates = [date for date in dates if len(date) >= 7 and date[:4].isdigit()]
        if valid_dates:
            unique_months = len(set(date[:7] for date in valid_dates))
        else:
            # If no valid dates, assume expenses are from 1 month
            unique_months = 1
        
        monthly_average = total_expenses / max(1, unique_months)
        
        # Category breakdown
        category_breakdown = {}
        for expense in expenses:
            category = expense.get('category', 'Other')
            amount = expense.get('amount', 0)
            # Convert to float if it's a string
            if isinstance(amount, str):
                try:
                    amount = float(amount.replace(',', ''))
                except (ValueError, AttributeError):
                    amount = 0
            elif not isinstance(amount, (int, float)):
                amount = 0
            amount = float(amount) if amount else 0
            
            if category not in category_breakdown:
                category_breakdown[category] = 0
            category_breakdown[category] += amount
        
        # Essential vs non-essential
        # Match categories from data_parser.py categorize_expenses()
        # Other is essential because uncategorized expenses are likely essential (bills, transfers, etc.)
        essential_categories = ['Food', 'Transport', 'Utilities', 'Healthcare', 'Education', 'Other']
        essential_amount = sum(
            category_breakdown.get(cat, 0) for cat in essential_categories
        )
        non_essential_amount = total_expenses - essential_amount
        
        return {
            "total_expenses": round(total_expenses, 2),
            "monthly_average": round(monthly_average, 2),
            "category_breakdown": category_breakdown,
            "essential_vs_non_essential": {
                "essential": round(essential_amount, 2),
                "non_essential": round(non_essential_amount, 2),
                "essential_percentage": round((essential_amount / max(1, total_expenses)) * 100, 1),
                "non_essential_percentage": round((non_essential_amount / max(1, total_expenses)) * 100, 1)
            },
            "expense_count": len(expenses)
        }
    
    def _calculate_savings_plan(self, basic_metrics: Dict[str, Any], 
                               financial_goal: str, goal_amount: float, 
                               city: str) -> Dict[str, Any]:
        """Calculate personalized savings plan"""
        monthly_average = basic_metrics.get('monthly_average', 0)
        essential_percentage = basic_metrics.get('essential_vs_non_essential', {}).get('essential_percentage', 70)
        
        # Estimate monthly income (assume expenses are 80% of income)
        estimated_monthly_income = monthly_average / 0.8
        
        # Calculate recommended savings rate
        if essential_percentage > 80:
            # High essential expenses, conservative savings
            recommended_savings_rate = 0.15
        elif essential_percentage > 60:
            # Moderate essential expenses, moderate savings
            recommended_savings_rate = 0.20
        else:
            # Low essential expenses, aggressive savings
            recommended_savings_rate = 0.25
        
        # Calculate monthly savings amount
        recommended_monthly_savings = estimated_monthly_income * recommended_savings_rate
        
        # Calculate time to reach goal
        if recommended_monthly_savings > 0:
            months_to_goal = goal_amount / recommended_monthly_savings
        else:
            months_to_goal = 999  # Very long time
        
        # Adjust for city cost of living
        city_multiplier = self.city_costs.get_cost_multiplier(city)
        adjusted_monthly_savings = recommended_monthly_savings / city_multiplier
        adjusted_months_to_goal = goal_amount / max(1, adjusted_monthly_savings)
        
        return {
            "financial_goal": financial_goal,
            "goal_amount": goal_amount,
            "recommended_monthly_savings": round(adjusted_monthly_savings, 2),
            "estimated_months_to_goal": round(adjusted_months_to_goal, 1),
            "recommended_savings_rate": round(recommended_savings_rate * 100, 1),
            "estimated_monthly_income": round(estimated_monthly_income, 2),
            "city_adjustment_factor": round(1 / city_multiplier, 2)
        }
    
    def _generate_insights(self, basic_metrics: Dict[str, Any], 
                          savings_plan: Dict[str, Any], 
                          ai_analysis: Dict[str, Any]) -> List[str]:
        """Generate personalized financial insights"""
        insights = []
        
        # Basic insights from metrics
        monthly_average = basic_metrics.get('monthly_average', 0)
        essential_percentage = basic_metrics.get('essential_vs_non_essential', {}).get('essential_percentage', 0)
        
        if monthly_average > 5000:
            insights.append("مصاريفك الشهرية مرتفعة نسبياً. يُنصح بمراجعة الميزانية")
        elif monthly_average < 2000:
            insights.append("مصاريفك الشهرية منخفضة نسبياً. يمكنك ادخار أكثر")
        
        if essential_percentage > 80:
            insights.append("نسبة المصاريف الأساسية عالية. حاول تقليل المصاريف الثانوية")
        elif essential_percentage < 50:
            insights.append("لديك مساحة جيدة للادخار. استفد من هذه الفرصة")
        
        # Savings plan insights
        months_to_goal = savings_plan.get('estimated_months_to_goal', 0)
        if months_to_goal > 24:
            insights.append("الهدف المالي سيحتاج وقت طويل. فكر في زيادة الادخار الشهري")
        elif months_to_goal < 6:
            insights.append("يمكنك تحقيق هدفك قريباً! استمر في الادخار")
        
        # Add AI insights if available
        ai_insights = ai_analysis.get('financial_insights', [])
        if ai_insights:
            insights.extend(ai_insights[:2])  # Add top 2 AI insights
        
        return insights[:5]  # Limit to 5 insights
    
    def _get_error_summary(self) -> Dict[str, Any]:
        """Get error summary when calculation fails"""
        return {
            "basic_metrics": {
                "total_expenses": 0,
                "monthly_average": 0,
                "category_breakdown": {},
                "essential_vs_non_essential": {"essential": 0, "non_essential": 0},
                "expense_count": 0
            },
            "savings_plan": {
                "financial_goal": "غير محدد",
                "goal_amount": 0,
                "recommended_monthly_savings": 0,
                "estimated_months_to_goal": 0,
                "recommended_savings_rate": 0,
                "estimated_monthly_income": 0,
                "city_adjustment_factor": 1
            },
            "insights": ["حدث خطأ في تحليل البيانات المالية"],
            "city_adjustment": {
                "city": "غير محدد",
                "cost_multiplier": 1,
                "adjusted_total": 0
            },
            "ai_analysis": {},
            "error": "فشل في تحليل البيانات المالية"
        }
    
    def get_category_recommendations(self, category_breakdown: Dict[str, Any]) -> List[str]:
        """Get recommendations based on spending categories"""
        recommendations = []
        
        # Find top spending categories
        sorted_categories = sorted(
            category_breakdown.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        if sorted_categories:
            top_category = sorted_categories[0]
            category_name = top_category[0]
            amount = top_category[1]
            
            if category_name == 'Food' and amount > 2000:
                recommendations.append("مصاريف الطعام مرتفعة. فكر في الطبخ المنزلي أكثر")
            elif category_name == 'Transport' and amount > 1500:
                recommendations.append("مصاريف المواصلات عالية. فكر في استخدام وسائل نقل أرخص")
            elif category_name == 'Shopping' and amount > 1000:
                recommendations.append("مصاريف التسوق مرتفعة. حدد قائمة مشتريات قبل التسوق")
        
        return recommendations
    
    def get_llm_input_data(self, expenses: List[Dict[str, Any]], city: str) -> Dict[str, Any]:
        """Prepare aggregated data for LLM analysis"""
        # Calculate category totals
        category_totals = {}
        for expense in expenses:
            category = expense.get('category', 'Other')
            amount = expense.get('amount', 0)
            category_totals[category] = category_totals.get(category, 0) + amount
        
        # Get top 5 categories
        top_categories = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Calculate total
        total_expenses = sum(category_totals.values())
        
        return {
            'total_expenses': round(total_expenses, 2),
            'expense_count': len(expenses),
            'top_categories': [
                {'category': cat, 'amount': round(amt, 2), 'percentage': round((amt/max(1, total_expenses))*100, 1)}
                for cat, amt in top_categories
            ],
            'city': city,
            'category_breakdown': {k: round(v, 2) for k, v in category_totals.items()}
        }
