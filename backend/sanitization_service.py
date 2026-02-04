import re
import json
from typing import Dict, List, Any, Union

class SanitizationService:
    def __init__(self):
        """Initialize sanitization service with patterns to scrub"""
        # Patterns for PII (Personally Identifiable Information)
        # Ordered from most specific to least specific to avoid overlap
        self.patterns = {
            "iban": r'SA\d{22}',
            "email": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            "card_number": r'\b(?:\d[ -]*?){13,16}\b',
            "phone": r'\+?\d{10,15}',
            "id_number": r'\b\d{10}\b',  # Saudi ID/Iqama is 10 digits
        }
    
    def sanitize_text(self, text: str) -> str:
        """Scrub PII from text"""
        if not text or not isinstance(text, str):
            return text
        
        sanitized = text
        for label, pattern in self.patterns.items():
            sanitized = re.sub(pattern, f"[{label.upper()}_REDACTED]", sanitized)
        
        return sanitized

    def sanitize_data(self, data: Union[Dict, List, Any]) -> Union[Dict, List, Any]:
        """Recursively sanitize data structures"""
        if isinstance(data, dict):
            return {k: self.sanitize_data(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self.sanitize_data(item) for item in data]
        elif isinstance(data, str):
            return self.sanitize_text(data)
        else:
            return data

    def sanitize_all(self, aggregated_data: Dict[str, Any], local_llm_reasoning: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize both the aggregated data and the local LLM reasoning.
        This is the final check before data leaves the local environment.
        """
        return {
            "sanitized_aggregated_data": self.sanitize_data(aggregated_data),
            "sanitized_reasoning": self.sanitize_data(local_llm_reasoning)
        }
