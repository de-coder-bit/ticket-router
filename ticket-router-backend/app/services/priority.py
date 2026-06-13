"""
Priority determination service
Calculates ticket priority based on multiple factors
"""
from typing import Dict, List
from datetime import datetime

# Priority levels
PRIORITY_LEVELS = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1
}

# SLA timeframes in hours
SLA_TIMES = {
    "critical": 1,
    "high": 4,
    "medium": 24,
    "low": 48
}

def determine_priority(
    classification: Dict[str, any],
    sentiment: Dict[str, any],
    ticket_title: str,
    customer_tier: str = "standard"
) -> Dict[str, any]:
    """
    Determine ticket priority based on multiple factors
    
    Args:
        classification: Result from classifier service
        sentiment: Result from sentiment service
        ticket_title: Ticket title
        customer_tier: Customer tier (premium, standard, basic)
    
    Returns:
        Dictionary with priority details
    """
    priority_score = 0
    factors = []
    
    # Factor 1: Classification-based priority
    category_priority = {
        "technical": 3,
        "billing": 4 if "refund" in str(classification.get("subcategory", "")).lower() else 2,
        "account": 3 if "login" in ticket_title.lower() else 2,
        "feature_request": 1,
        "general_inquiry": 1
    }
    
    category = classification.get("category", "general_inquiry")
    priority_score += category_priority.get(category, 1)
    factors.append(f"Category: {category} (weight={category_priority.get(category, 1)})")
    
    # Factor 2: Sentiment-based priority
    sentiment_score = abs(sentiment.get("score", 0))
    if sentiment.get("is_urgent"):
        priority_score += 2
        factors.append("Urgent sentiment detected (+2)")
    elif sentiment.get("sentiment") in ["negative", "very_negative"]:
        priority_score += 1
        factors.append("Negative sentiment (+1)")
    
    # Factor 3: Customer tier
    tier_multiplier = {
        "premium": 1.5,
        "standard": 1.0,
        "basic": 0.8
    }
    multiplier = tier_multiplier.get(customer_tier.lower(), 1.0)
    
    # Factor 4: Keywords indicating high priority
    high_priority_keywords = [
        "down", "outage", "not working", "critical", "emergency",
        "production", "data loss", "security", "breach", "urgent"
    ]
    
    title_lower = ticket_title.lower()
    for keyword in high_priority_keywords:
        if keyword in title_lower:
            priority_score += 2
            factors.append(f"High-priority keyword '{keyword}' (+2)")
            break
    
    # Calculate final priority
    final_score = priority_score * multiplier
    
    if final_score >= 6:
        priority = "critical"
    elif final_score >= 4:
        priority = "high"
    elif final_score >= 2:
        priority = "medium"
    else:
        priority = "low"
    
    # Calculate response SLA
    sla_hours = SLA_TIMES[priority]
    
    return {
        "priority": priority,
        "priority_level": PRIORITY_LEVELS[priority],
        "score": round(final_score, 1),
        "sla_hours": sla_hours,
        "sla_deadline": calculate_deadline(sla_hours),
        "factors_considered": factors,
        "requires_immediate": priority in ["critical", "high"],
        "customer_tier": customer_tier
    }

def calculate_deadline(hours: int) -> str:
    """Calculate SLA deadline timestamp"""
    from datetime import datetime, timedelta
    deadline = datetime.now() + timedelta(hours=hours)
    return deadline.strftime("%Y-%m-%d %H:%M:%S")

def get_next_steps(priority_result: Dict[str, any]) -> List[str]:
    """Get recommended next steps based on priority"""
    steps = []
    priority = priority_result["priority"]
    
    if priority == "critical":
        steps.extend([
            "🔴 IMMEDIATE: Assign to on-call engineer",
            "Send SMS alert to team lead",
            "Create incident report",
            "Update status page if customer-facing",
            "Schedule follow-up in 1 hour"
        ])
    elif priority == "high":
        steps.extend([
            "🟠 Assign within 30 minutes",
            "Send email notification to team",
            "Add to sprint board as urgent",
            "Schedule follow-up in 4 hours"
        ])
    elif priority == "medium":
        steps.extend([
            "🟡 Assign within 1 business day",
            "Add to regular queue",
            "Schedule follow-up in 24 hours"
        ])
    else:
        steps.extend([
            "🟢 Assign within 2 business days",
            "Add to backlog",
            "Schedule follow-up in 48 hours"
        ])
    
    return steps

def auto_route_ticket(priority_result: Dict[str, any]) -> str:
    """Determine which team/queue to route the ticket to"""
    priority = priority_result["priority"]
    
    routing = {
        "critical": "Critical Response Team (Immediate)",
        "high": "Senior Support Queue",
        "medium": "Standard Support Queue",
        "low": "General Support Queue"
    }
    
    return routing.get(priority, "Support Queue")