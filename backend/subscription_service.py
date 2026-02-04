"""
Subscription Detection Service
Detects recurring payments (Netflix, Spotify, STC, Electricity, etc.)
"""
from typing import List, Dict, Any
import re

class SubscriptionService:
    def __init__(self):
        """Initialize Subscription Service"""
        # Common Saudi and international subscription keywords
        self.subscription_keywords = [
            r'netflix', r'spotify', r'youtube', r'apple', r'google', r'amazon', r'prime',
            r'stc', r'mobily', r'zain', r'salama', r'tawuniya', r'bupa',
            r'electricity', r'water', r'gas', r'seco', r'nwc',
            r'gym', r'fitness', r'club', r'membership',
            r'insurance', r'premium', r'subscription', r'recurring'
        ]
        
    def detect_subscriptions(self, expenses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Detect recurring payments from expense list
        """
        detected = []
        seen_descriptions = {}
        
        for exp in expenses:
            desc = exp.get('description', '').lower()
            amount = exp.get('amount', 0)
            
            # Check for keywords
            is_subscription = False
            for pattern in self.subscription_keywords:
                if re.search(pattern, desc):
                    is_subscription = True
                    break
            
            if is_subscription:
                # Group by description to find frequency
                if desc not in seen_descriptions:
                    seen_descriptions[desc] = {
                        'description': exp.get('description'),
                        'category': exp.get('category'),
                        'amounts': [],
                        'dates': []
                    }
                
                seen_descriptions[desc]['amounts'].append(amount)
                seen_descriptions[desc]['dates'].append(exp.get('date'))
        
        # Filter for truly recurring (seen more than once or matches strong keywords)
        for desc, data in seen_descriptions.items():
            avg_amount = sum(data['amounts']) / len(data['amounts'])
            detected.append({
                'name': data['description'],
                'category': data['category'],
                'average_amount': avg_amount,
                'frequency': 'Monthly' if len(data['amounts']) > 1 else 'Detected',
                'count': len(data['amounts'])
            })
            
        return detected
