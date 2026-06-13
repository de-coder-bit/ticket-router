"""
Ticket classification service
Categorizes support tickets into different departments
"""
from typing import Dict, List, Optional
import re

# Predefined categories and keywords
CATEGORIES = {
    "technical": [
        "bug", "error", "crash", "not working", "failed", "issue", 
        "problem", "broken", "glitch", "freeze", "slow", "performance"
    ],
    "billing": [
        "invoice", "payment", "charge", "refund", "price", "cost", 
        "subscription", "bill", "credit card", "paypal", "transaction"
    ],
    "account": [
        "login", "password", "sign in", "access", "account", "profile",
        "username", "authentication", "2fa", "verification"
    ],
    "feature_request": [
        "suggest", "improve", "enhance", "new feature", "add", "wish",
        "capability", "functionality", "option", "ability"
    ],
    "general_inquiry": [
        "how to", "what is", "help with", "question about", "explain",
        "guide", "tutorial", "documentation", "info"
    ]
}

def classify_ticket(title: str, description: str) -> Dict[str, any]:
    """
    Classify a support ticket into a category
    
    Args:
        title: Ticket title/subject
        description: Ticket description text
    
    Returns:
        Dictionary with classification results
    """
    # Combine title and description for analysis
    text = f"{title} {description}".lower()
    
    # Calculate scores for each category
    scores = {}
    for category, keywords in CATEGORIES.items():
        score = sum(1 for keyword in keywords if keyword in text)
        scores[category] = score
    
    # Find the best match
    best_category = max(scores, key=scores.get)
    confidence = scores[best_category] / max(1, sum(scores.values()))
    
    # If no keywords matched, default to general_inquiry
    if scores[best_category] == 0:
        best_category = "general_inquiry"
        confidence = 0.5
    
    # Map category to team
    team_mapping = {
        "technical": "Engineering Team",
        "billing": "Finance Team", 
        "account": "Customer Support Team",
        "feature_request": "Product Team",
        "general_inquiry": "Support Team"
    }
    
    return {
        "category": best_category,
        "assigned_team": team_mapping.get(best_category, "Support Team"),
        "confidence": round(confidence, 2),
        "scores": scores,
        "requires_immediate": best_category in ["technical", "billing"]
    }

def get_subcategory(ticket_text: str, category: str) -> str:
    """Get more specific subcategory within a main category"""
    text = ticket_text.lower()
    
    subcategories = {
        "technical": {
            "backend": ["api", "database", "server", "backend", "data"],
            "frontend": ["ui", "interface", "display", "layout", "button"],
            "mobile": ["app", "ios", "android", "mobile"],
            "security": ["security", "vulnerability", "breach", "hack"]
        },
        "billing": {
            "refund": ["refund", "money back", "reimbursement"],
            "overcharge": ["overcharged", "too much", "incorrect charge"],
            "subscription": ["cancel", "renew", "upgrade", "downgrade"]
        },
        "account": {
            "login_issues": ["can't login", "forgot password", "locked"],
            "profile_update": ["change email", "update info", "edit profile"],
            "verification": ["verify", "confirm", "authenticate"]
        }
    }
    
    if category in subcategories:
        for subcat, keywords in subcategories[category].items():
            if any(keyword in text for keyword in keywords):
                return subcat
    
    return "general"

def extract_key_entities(ticket_text: str) -> Dict[str, List[str]]:
    """Extract key entities from ticket text"""
    text = ticket_text.lower()
    
    entities = {
        "error_codes": re.findall(r'error\s+(\d+)', text, re.IGNORECASE),
        "urls": re.findall(r'https?://[^\s]+', text),
        "email": re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text),
        "dates": re.findall(r'\d{1,2}/\d{1,2}/\d{2,4}', text),
        "order_numbers": re.findall(r'order\s*#?\s*(\d+)', text, re.IGNORECASE)
    }
    
    return {k: v for k, v in entities.items() if v}