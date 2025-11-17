import json
import os

class CityCosts:
    def __init__(self):
        """Initialize city costs data from JSON file"""
        self.costs_data = self._load_city_costs()
    
    def _load_city_costs(self):
        """Load city costs from JSON file"""
        try:
            # Get the directory of this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up one level to reach the data directory
            data_dir = os.path.join(os.path.dirname(current_dir), 'data')
            json_path = os.path.join(data_dir, 'city_costs.json')
            
            with open(json_path, 'r', encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            print("Warning: city_costs.json not found, using default values")
            return {
                "Riyadh": 1.2,
                "Jeddah": 1.1,
                "Dammam": 1.0,
                "Abha": 0.9
            }
        except Exception as e:
            print(f"Error loading city costs: {e}")
            return {"Riyadh": 1.0}  # Default fallback
    
    def get_cost_multiplier(self, city_name):
        """Get cost of living multiplier for a specific city"""
        return self.costs_data.get(city_name, 1.0)
    
    def get_available_cities(self):
        """Get list of all available cities"""
        return list(self.costs_data.keys())
    
    def adjust_expenses_by_city(self, expenses, city_name):
        """Adjust expenses based on city cost of living"""
        multiplier = self.get_cost_multiplier(city_name)
        
        adjusted_expenses = []
        for expense in expenses:
            adjusted_expense = expense.copy()
            adjusted_expense['amount'] = round(expense['amount'] * multiplier, 2)
            adjusted_expenses.append(adjusted_expense)
        
        return adjusted_expenses
