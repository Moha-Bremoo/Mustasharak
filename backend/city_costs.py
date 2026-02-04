import json
import os
from city_cost_service import CityCostService

class CityCosts:
    def __init__(self):
        """Initialize city costs using CityCostService"""
        self.city_cost_service = CityCostService()
    
    def get_cost_multiplier(self, city_name):
        """Get cost of living multiplier for a specific city from dynamic service"""
        return self.city_cost_service.get_city_multiplier(city_name)
    
    def get_available_cities(self):
        """Get list of common Saudi cities"""
        return [
            "Riyadh", "Jeddah", "Mecca", "Medina", "Dammam", 
            "Khobar", "Dhahran", "Taif", "Buraidah", "Tabuk", 
            "Hail", "Abha", "Jazan", "Najran", "Al Bahah", 
            "Al Jouf", "Qassim"
        ]
    
    def adjust_expenses_by_city(self, expenses, city_name):
        """Adjust expenses based on city cost of living"""
        multiplier = self.get_cost_multiplier(city_name)
        
        adjusted_expenses = []
        for expense in expenses:
            adjusted_expense = expense.copy()
            # Ensure amount is numeric
            amount = expense.get('amount', 0)
            if isinstance(amount, str):
                try:
                    amount = float(amount.replace(',', ''))
                except:
                    amount = 0
            
            adjusted_expense['amount'] = round(amount * multiplier, 2)
            adjusted_expenses.append(adjusted_expense)
        
        return adjusted_expenses
